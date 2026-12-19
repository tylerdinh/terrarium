import re
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from terrarium.requests import Choose, Embed, Generate, Message, Score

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

    def _prompt(self, messages: list[Message]) -> str:
        """Renders chat messages into the model's prompt text, ready for the assistant's reply."""
        return self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, **self.template_kwargs
        )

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
        replies: list[str] = []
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
                    **sampling,
                )
            new_tokens = output[:, inputs["input_ids"].shape[1]:]
            for text in self.tokenizer.batch_decode(new_tokens, skip_special_tokens=True):
                replies.append(THINK.sub("", text).split("</think>")[-1].strip())
        return replies

    def choose(self, requests: list[Choose]) -> list[int]:
        """Picks, for each request, the option with the highest mean token log-probability."""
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
        return [max(range(len(values)), key=values.__getitem__) for values in scores.values()]

    def score(self, requests: list[Score]) -> list[float]:
        """Returns the expected value of the first answer digit, scaled to [0, 1]."""
        results: list[float] = []
        for chunk in self._chunks(requests):
            sequences = [self.tokenizer(self._prompt(r.messages), add_special_tokens=False)["input_ids"] for r in chunk]
            logits, _ = self._forward(sequences, 1)
            for row, request in enumerate(chunk):
                digits = [self.tokenizer.convert_tokens_to_ids(str(d)) for d in range(request.low, request.high + 1)]
                probs = torch.softmax(logits[row, -1, digits], dim=-1)
                values = torch.arange(request.low, request.high + 1, device=self.device, dtype=probs.dtype)
                expected = (probs * values).sum().item()
                results.append((expected - request.low) / max(request.high - request.low, 1))
        return results

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Returns the normalized mean of the model's last hidden states over each text."""
        vectors: list[list[float]] = []
        for chunk in self._chunks(requests):
            inputs = self.tokenizer([r.text for r in chunk], return_tensors="pt", padding=True).to(self.device)
            with torch.no_grad():
                hidden = self.model(**inputs, output_hidden_states=True).hidden_states[-1].float()
            mask = inputs["attention_mask"].unsqueeze(-1).float()
            pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
            pooled = torch.nn.functional.normalize(pooled, dim=-1)
            vectors.extend(pooled.cpu().tolist())
        return vectors
