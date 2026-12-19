import re
import time
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from terrarium.requests import Choose, Embed, Generate, Message, Score, Usage

THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


def pick_device(device: str) -> str:
    """Resolves "auto" to the best available device."""
    if device != "auto":
        return device
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class HuggingFaceBackend:
    name = "hf"

    def __init__(
        self,
        model: str = "Qwen/Qwen3-4B-Instruct-2507",
        device: str = "auto",
        dtype: str = "auto",
        temperature: float = 0.7,
        top_p: float = 1.0,
        thinking: bool = False,
        chat_template_kwargs: dict[str, Any] | None = None,
        micro_batch: int = 8,
    ):
        """Loads a local chat model and answers requests in batches.

        Args:
            model: A Hugging Face model id or local path.
            device: "auto", "cuda", "mps" or "cpu".
            dtype: "auto" to use the checkpoint's precision, or a torch dtype name like "bfloat16".
            temperature: Sampling temperature for generate requests; 0 means greedy decoding.
            top_p: Nucleus sampling threshold.
            thinking: Whether to let models with a thinking mode think before answering.
            chat_template_kwargs: Extra variables passed to the chat template.
            micro_batch: Most sequences sent through the model at once.
        """
        self.model_id = model
        self.device = pick_device(device)
        self.temperature = temperature
        self.top_p = top_p
        self.template_kwargs = {"enable_thinking": thinking, **(chat_template_kwargs or {})}
        self.micro_batch = micro_batch
        self.tokenizer = AutoTokenizer.from_pretrained(model)
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        torch_dtype = "auto" if dtype == "auto" else getattr(torch, dtype)
        self.model = AutoModelForCausalLM.from_pretrained(model, dtype=torch_dtype).to(self.device)
        self.model.eval()
        self.stop_ids = self._stop_ids()

    def describe(self) -> dict[str, Any]:
        """Returns the model, its exact revision when known, and the sampling settings for the run log."""
        return {
            "name": self.name,
            "model": self.model_id,
            "revision": getattr(self.model.config, "_commit_hash", None),
            "device": self.device,
            "dtype": str(self.model.dtype).removeprefix("torch."),
            "temperature": self.temperature,
            "top_p": self.top_p,
            "chat_template_kwargs": self.template_kwargs,
            "stop_tokens": self.tokenizer.convert_ids_to_tokens(self.stop_ids),
        }

    def _stop_ids(self) -> list[int]:
        """Returns every token that ends a reply: the model's end-of-sequence tokens and its end-of-turn token.

        Some checkpoints list only an end-of-text token, so generation would run past the end
        of the assistant's turn and write the next user turn itself. The end-of-turn token is
        read from the chat template: whatever special tokens it puts right after an assistant
        message.
        """
        stops: set[int] = set()
        for value in (self.model.generation_config.eos_token_id, self.tokenizer.eos_token_id):
            if isinstance(value, int):
                stops.add(value)
            elif value:
                stops.update(value)
        marker = "TERRARIUM_REPLY_END"
        try:
            rendered = self.tokenizer.apply_chat_template(
                [{"role": "user", "content": "Hi."}, {"role": "assistant", "content": marker}],
                tokenize=False,
                **self.template_kwargs,
            )
        except Exception:
            return sorted(stops)
        after = rendered.split(marker, 1)[-1] if marker in rendered else ""
        special = set(self.tokenizer.all_special_ids) | {
            index for index, token in self.tokenizer.added_tokens_decoder.items() if token.special
        }
        for token in self.tokenizer(after, add_special_tokens=False)["input_ids"]:
            if token not in special:
                break
            stops.add(token)
        return sorted(stops)

    def _reply_tokens(self, tokens: list[int]) -> list[int]:
        """Cuts generated tokens at the first token that ends the reply."""
        for position, token in enumerate(tokens):
            if token in self.stop_ids:
                return tokens[:position]
        return tokens

    def _prompt(self, messages: list[Message]) -> str:
        """Renders chat messages into the model's prompt text, ready for the assistant's reply."""
        return self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, **self.template_kwargs
        )

    @staticmethod
    def _account(requests: list[Any], start: float, tokens: list[tuple[int, int]]) -> None:
        """Sets each request's usage, sharing the call's wall time equally among its requests.

        Args:
            requests: The requests answered by one call, in order.
            start: The `time.perf_counter()` reading taken when the call began.
            tokens: Input and output token counts, one pair per request.
        """
        seconds = (time.perf_counter() - start) / max(len(requests), 1)
        for request, (tokens_in, tokens_out) in zip(requests, tokens):
            request.usage = Usage(tokens_in=tokens_in, tokens_out=tokens_out, seconds=seconds)

    def _chunks(self, items: list[Any]) -> list[list[Any]]:
        """Splits items into micro-batches."""
        return [items[start:start + self.micro_batch] for start in range(0, len(items), self.micro_batch)]

    def _forward(self, sequences: list[list[int]], keep: int) -> tuple[torch.Tensor, torch.Tensor]:
        """Runs left-padded token sequences through the model, keeping logits only for the last positions.

        Computing logits for every position of a long prompt over the whole vocabulary
        takes far more memory than the model itself, so only the last `keep` are computed.

        Args:
            sequences: Token ids, one list per sequence.
            keep: How many final positions to return logits for.

        Returns:
            The logits for the last `keep` positions and the attention mask.
        """
        width = max(len(sequence) for sequence in sequences)
        pad = self.tokenizer.pad_token_id
        ids = torch.tensor([[pad] * (width - len(s)) + s for s in sequences], device=self.device)
        mask = torch.tensor([[0] * (width - len(s)) + [1] * len(s) for s in sequences], device=self.device)
        positions = (mask.cumsum(-1) - 1).clamp(min=0)
        with torch.no_grad():
            output = self.model(input_ids=ids, attention_mask=mask, position_ids=positions, logits_to_keep=keep)
        return output.logits.float(), mask

    def generate(self, requests: list[Generate]) -> list[str]:
        """Samples replies in micro-batches, seeding each batch from its first request."""
        start = time.perf_counter()
        replies: list[str] = []
        tokens: list[tuple[int, int]] = []
        for chunk in self._chunks(requests):
            prompts = [self._prompt(request.messages) for request in chunk]
            inputs = self.tokenizer(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(self.device)
            torch.manual_seed(chunk[0].seed)
            sampling = {"do_sample": True, "temperature": self.temperature, "top_p": self.top_p} if self.temperature > 0 else {"do_sample": False}
            with torch.no_grad():
                output = self.model.generate(
                    **inputs,
                    max_new_tokens=max(request.max_tokens for request in chunk),
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.stop_ids,
                    **sampling,
                )
            new_tokens = [self._reply_tokens(row) for row in output[:, inputs["input_ids"].shape[1]:].tolist()]
            prompt_lengths = inputs["attention_mask"].sum(dim=1).tolist()
            tokens.extend(zip(prompt_lengths, [len(row) for row in new_tokens]))
            for text in self.tokenizer.batch_decode(new_tokens, skip_special_tokens=True):
                replies.append(THINK.sub("", text).split("</think>")[-1].strip())
        self._account(requests, start, tokens)
        return replies

    def choose(self, requests: list[Choose]) -> list[int]:
        """Picks, for each request, the option with the highest mean token log-probability."""
        start = time.perf_counter()
        pairs = []
        for index, request in enumerate(requests):
            prompt_ids = self.tokenizer(self._prompt(request.messages), add_special_tokens=False)["input_ids"]
            for option in request.options:
                option_ids = self.tokenizer(option, add_special_tokens=False)["input_ids"]
                pairs.append((index, prompt_ids, option_ids))
        scores: dict[int, list[float]] = {index: [] for index in range(len(requests))}
        for chunk in self._chunks(pairs):
            keep = max(len(option) for _, _, option in chunk) + 1
            logits, _ = self._forward([prompt + option for _, prompt, option in chunk], keep)
            log_probs = torch.log_softmax(logits, dim=-1)
            for row, (index, _, option) in enumerate(chunk):
                count = len(option)
                positions = torch.arange(keep - count - 1, keep - 1, device=self.device)
                tokens = torch.tensor(option, device=self.device)
                scores[index].append(log_probs[row, positions, tokens].mean().item())
        tokens_in = [0] * len(requests)
        for index, prompt, option in pairs:
            tokens_in[index] += len(prompt) + len(option)
        self._account(requests, start, [(count, 0) for count in tokens_in])
        return [max(range(len(values)), key=values.__getitem__) for values in scores.values()]

    def score(self, requests: list[Score]) -> list[float]:
        """Returns the expected value of the first answer digit, scaled to [0, 1]."""
        start = time.perf_counter()
        results: list[float] = []
        tokens: list[tuple[int, int]] = []
        for chunk in self._chunks(requests):
            sequences = [self.tokenizer(self._prompt(r.messages), add_special_tokens=False)["input_ids"] for r in chunk]
            tokens.extend((len(sequence), 0) for sequence in sequences)
            logits, _ = self._forward(sequences, 1)
            for row, request in enumerate(chunk):
                digits = [self.tokenizer.convert_tokens_to_ids(str(d)) for d in range(request.low, request.high + 1)]
                probs = torch.softmax(logits[row, -1, digits], dim=-1)
                values = torch.arange(request.low, request.high + 1, device=self.device, dtype=probs.dtype)
                expected = (probs * values).sum().item()
                results.append((expected - request.low) / max(request.high - request.low, 1))
        self._account(requests, start, tokens)
        return results

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Returns the normalized mean of the model's last hidden states over each text."""
        start = time.perf_counter()
        vectors: list[list[float]] = []
        tokens: list[tuple[int, int]] = []
        for chunk in self._chunks(requests):
            inputs = self.tokenizer([r.text for r in chunk], return_tensors="pt", padding=True).to(self.device)
            tokens.extend((length, 0) for length in inputs["attention_mask"].sum(dim=1).tolist())
            with torch.no_grad():
                hidden = self.model(**inputs, output_hidden_states=True).hidden_states[-1].float()
            mask = inputs["attention_mask"].unsqueeze(-1).float()
            pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
            pooled = torch.nn.functional.normalize(pooled, dim=-1)
            vectors.extend(pooled.cpu().tolist())
        self._account(requests, start, tokens)
        return vectors
