# Frutiger Aero and Gen X Soft Club: design research for the Terrarium viewer

Research date: 2026-12-19. Scope: restyle `viewer/` (React, React Three Fiber, plain CSS) around Frutiger Aero and Gen X Soft Club, using the game Frutiger Space as the main reference. Images are in `frutiger-aero/images/` and are git-ignored by the existing `docs/research/*/images/` rule. They are copyrighted references, kept here for private design use only.

## 1. The two aesthetics

### Frutiger Aero

- **What it is.** CARI's entry calls it a corporate tech aesthetic of roughly 2005 to 2013. Its motifs are skeuomorphic UI, glossy and glassy materials, Frutiger-style humanist sans-serifs, tertiary colour palettes, aurora borealis photos, bokeh, and macro photos of grass. CARI also lists "Aero", "Aqua" and "Web 2.0" as alternate names. [CARI: Frutiger Aero](https://cari.institute/aesthetics/frutiger-aero)
- **Name.** It joins Windows Vista's "Aero" design guideline with Adrian Frutiger's typeface Frutiger. CARI says Frutiger inspired Vista's Segoe UI. [CARI](https://cari.institute/aesthetics/frutiger-aero)
- **Who named it, and when.** CARI's own sources disagree, so both versions are recorded here:
  - CARI's aesthetic page says the term was "coined by Sofi Lee". Its credits block lists "Froyo Tam, Sofi Xian". [CARI](https://cari.institute/aesthetics/frutiger-aero)
  - CARI's history page says Sofi Xian proposed "Frutiger Colorful" and Froyo Tam added "Aero", so the two share credit. It dates the original Frutiger Aero Facebook group to **2018-01-18**. [CARI history](https://www.cari.institute/history)
  - The CARI Are.na channel (Froyo Tam, created 2018-06-24) says "Term coined by CARI member Sofi Lee" and "Most examples here found & compiled by Evan Collins". [Are.na channel](https://www.are.na/froyo-tam/frutiger-aero)
  - The commonly repeated "2017" date comes only from secondary sources (Wikipedia/Wikiwand, Know Your Meme, Dazed). Wikipedia says Sofi Xian was formerly Sofia Lee. CARI's own history page points to 2018. [Wikiwand](https://wikiwand.com/en/articles/Frutiger_aero), [Dazed](https://www.dazeddigital.com/life-culture/article/58103/1/what-is-frutiger-aero-aesthetic-tikt)
- **Revival.** Wikipedia reports a 2023 revival among Gen Z as nostalgia. This rests on a secondary source only. [Wikiwand](https://wikiwand.com/en/articles/Frutiger_aero)
- **Frutiger Aero Archive** (frutigeraeroarchive.org) was **not used**. Its `robots.txt` lists `Claude-Code`, `Claude-User`, `ClaudeBot` and `anthropic-ai` under `Disallow: /`. I fetched its homepage once before reading `robots.txt`, then stopped and threw the copy away. None of its definitions, categories or images appear in this document. To use it, browse it yourself and add references by hand.

### Gen X Soft Club

- **What it is.** CARI places it from the early 1990s to the mid 2000s. The founding description is by Sloane Angel Hilton, who created the original group. It contrasts the look with Y2K and McBling: "much more 'natural'" models, nude lipstick, natural leathers, and muted greens, beiges, tans, greys and black. Its futurism is "more terrestrial … a mix of sterile and organic". It also lists Helvetica inspired by NYC subway signs and "the rise of a minimalist design revival". [CARI: Gen X Soft Club](https://cari.institute/aesthetics/gen-x-soft-club)
- **More detail from the CARI Are.na channel** (Evan Collins, created 2018-06-26), which carries Hilton's longer text:
  - It dates the movement's "rise and fall between the years 1996-2002".
  - It lists bleach bypass, cross-processing and the "Lomo effect" in photography.
  - Its music is French house, big beat, trance, UK garage and "easy listening", or "less Pure Moods and more Cafe Del Mar".
  - "Soft Club" means club culture trickling down into the mainstream.
  - [Are.na channel](https://www.are.na/evan-collins-1522646491/gen-x-soft-club)
- **Name history.** Hilton created the group on **2017-02-21** as "Gen X Young/Adult Contemporary and Soft Club". It was shortened to "Gen-X Soft Club" in 2020 at the suggestion of community member inbtwn. [CARI history](https://www.cari.institute/history)
- **Dates disagree.** CARI's page says early 1990s to mid 2000s. Hilton's text says 1996 to 2002. Use 1996 to 2002 as the core years.

### How they differ and overlap

| | Frutiger Aero | Gen X Soft Club |
|---|---|---|
| Era (CARI) | Mid 2000s to early 2010s | Early 1990s to mid 2000s (core 1996 to 2002) |
| Mood | Optimistic corporate tech, nature plus technology | Urbane, chilled, minimal, "sterile and organic" |
| Colour | Saturated sky blue, grass green, aqua, lime | Muted: blue-greys, beige, tan, pale aqua, deep ultramarine |
| Surface | Gloss, glass, bubbles, reflections | Matte, frosted, translucent plastic, blur |
| Type | Humanist sans: Frutiger, Myriad, Segoe | Helvetica, lowercase, small and widely spaced |
| Image | Aurora, grass macro, water, orbs | Motion blur, horizons, cross-processed photos, empty interiors |

**Overlap.** Both use blue water and sky, translucent materials, and a calm, hopeful view of technology. Soft Club is the quieter, earlier relative. The useful blend for Terrarium is **Aero's daylight world with Soft Club's restraint**: Aero supplies the materials and light, and Soft Club supplies the muted palette, the whitespace and the small type. This mapping is my own synthesis, not CARI's.

## 2. Frutiger Space

- **Verified: it exists.** Steam lists *Frutiger Space* (app 3591510) by Studio Ginestra, who is also the publisher.
  - Genres: Adventure, Casual, Indie, Massively Multiplayer.
  - Platform: Windows 10 or later, 64-bit.
  - Release date: **"11 Mar, 2027"**, marked "coming soon". Steam's API also lists a "Demo Release Date Trailer".
  - [Steam](https://store.steampowered.com/app/3591510/Frutiger_Space/)
- **What it is.** Steam calls it "a social multiplayer game that brings the optimistic vibes of the mid-2000s internet to life". Players dress up a **Webiie**, decorate a page and a home, and race **Dorfins** (dolphins) on sky rivers above the clouds in lobbies of up to 20 players. [Steam](https://store.steampowered.com/app/3591510/Frutiger_Space/)
- **Who makes it.** The studio press page says Studio Ginestra is an independent Italian developer. "blaze" is founder and lead developer, and volunteers help with music, marketing and community. That page and VICE (Shaun Cichacki, 2025-05-07) still call the avatars "Meeples". VICE says they look "exactly like the familiar MSN Messenger icons". [Studio Ginestra](https://studioginestra.pages.dev/frutiger-space), [VICE](https://www.vice.com/en/article/do-you-miss-the-windows-vista-vibe-frutiger-space-is-an-upcoming-social-multiplayer-game-specifically-for-you-then/)

**What its visuals do.** These notes come from the nine Steam screenshots in the gallery. Hex values are averages I sampled from them.

- **Palette.** Sky blue `#3396F4` fading to near-white `#D4EAFE` at the horizon. Pale periwinkle floor tiles `#95B1D5` and `#90B6EC` with white grout. Pool water `#86CAF5`. Grass `#78C86C`. UI backgrounds in mint-white `#F4FDE8`. Shadows are blue, never grey or black.
- **Lighting.** High-key daylight. Fill light is strong enough that shadows stay light blue, and the sun sits high. The train interior uses visible god-rays. The night club scene is the only dark palette: violet and navy with emissive panels.
- **Materials.**
  - Avatars are **gummy, translucent jelly**: candy colours, strong rim light, inner glow and soft specular highlights. Brightness comes from inside the body, not from flat shading.
  - Floors are glazed square tiles with crisp white grout, which is almost exactly Terrarium's grid.
  - Glass panes, white curved architecture and dotted halftone patterns appear throughout.
- **UI.**
  - Floating frosted cards with large radii, thin white borders and a soft blue drop shadow (build mode, dress-up, track editor).
  - One saturated green "Done" or "Try it" pill per screen, with every other control ghost or white.
  - Speech bubbles are small white rounded rectangles with dark text and a short tail.
  - The dialogue box is a white glass card with a pale aqua header strip.
  - Key hints use small keycap chips.
- **Motion.** From stills only (I watched no video): bubbles drift in the air, avatars pose expressively, and floating islands and balloons suggest bob and drift. I can't make claims about timing.

## 3. Gallery

Every path is relative to `docs/research/`. Owner means the original rights holder where it is known. "Via Are.na" means the image came from a CARI-curated channel.

| # | File | Source | Owner | What to take from it |
|---|---|---|---|---|
| 1 | `frutiger-aero/images/frutiger-space-tiled-plaza-hub.jpg` | [Steam ss_d0e2de16…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/d0e2de16180a8e6c15aaed381a6f1f7b5c7fd22c/ss_d0e2de16180a8e6c15aaed381a6f1f7b5c7fd22c.1920x1080.jpg) | Studio Ginestra | **Closest match to Terrarium.** Gummy agents on a blue-tiled grid with white grout and small white speech bubbles. Copy the tile tone, the bubble style and the translucent bodies. |
| 2 | `frutiger-aero/images/frutiger-space-dorfin-sky-river.jpg` | [Steam ss_60e6bd13…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/60e6bd136b806ba359c17d9125ea5d5f13e3e419/ss_60e6bd136b806ba359c17d9125ea5d5f13e3e419.1920x1080.jpg) | Studio Ginestra | Bubbles with rim highlights over a cloud sky. Floating islands in the distance. The aqua glass "tube" meter is a model for the timeline. |
| 3 | `frutiger-aero/images/frutiger-space-meadow-picnic-dome.jpg` | [Steam ss_81e1893c…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/81e1893c1b7ce09e94f3cf91d0f9c3c0e6bd41c3/ss_81e1893c1b7ce09e94f3cf91d0f9c3c0e6bd41c3.1920x1080.jpg) | Studio Ginestra | A halftone sky dome with hexagon line art, as an alternative to a photo sky. Shows how saturated green can become; treat that as a limit. |
| 4 | `frutiger-aero/images/frutiger-space-club-stage-night.jpg` | [Steam ss_4f574c27…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/4f574c2784651e8ffa253bf0ad387a4a7185fae0/ss_4f574c2784651e8ffa253bf0ad387a4a7185fae0.1920x1080.jpg) | Studio Ginestra | A night palette in which jelly avatars glow against violet and navy. A reference for a dark network variant. Its stars and confetti show where to stop. |
| 5 | `frutiger-aero/images/frutiger-space-greenhouse-build-ui.jpg` | [Steam ss_29509cc9…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/29509cc9d43f2026b9d42e1e423efe73cefce83f/ss_29509cc9d43f2026b9d42e1e423efe73cefce83f.1920x1080.jpg) | Studio Ginestra | Small floating glass cards in the corners and a compact tool dock. The UI stays out of the scene's way. |
| 6 | `frutiger-aero/images/frutiger-space-dress-up-ui.jpg` | [Steam ss_731c955a…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/731c955a21b84b903292401426cda787464d224c/ss_731c955a21b84b903292401426cda787464d224c.1920x1080.jpg) | Studio Ginestra | A dense panel kept calm with one rounded humanist font, mint-white glass and a single green primary button. Also a close look at the jelly material. |
| 7 | `frutiger-aero/images/frutiger-space-atrium-interior.jpg` | [Steam ss_3e9a43bb…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/3e9a43bb4a56163f91528aa27a88edfd479f61b1/ss_3e9a43bb4a56163f91528aa27a88edfd479f61b1.1920x1080.jpg) | Studio Ginestra | White curved architecture, bright tile floor, translucent avatars and a white speech bubble. Shows high-key light without blowing out. |
| 8 | `frutiger-aero/images/frutiger-space-track-editor-ui.jpg` | [Steam ss_9cc0ce4e…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/9cc0ce4ea89ffc14735a4197d99fe659e8899d26/ss_9cc0ce4ea89ffc14735a4197d99fe659e8899d26.1920x1080.jpg) | Studio Ginestra | Editor chrome: a pill toolbar, segmented tabs, keycap hints and a glossy blue header card. A model for the bottom timeline bar. |
| 9 | `frutiger-aero/images/frutiger-space-train-dialogue-box.jpg` | [Steam ss_4fa5865f…](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3591510/4fa5865fadf7649721c2f7ce66078ada6264bf96/ss_4fa5865fadf7649721c2f7ce66078ada6264bf96.1920x1080.jpg) | Studio Ginestra | A dialogue card with a speaker name strip and plain body text, which suits transcript entries. Also warm god-rays. |
| 10 | `frutiger-aero/images/frutiger-space-key-art-background.png` | [Steam page_bg_raw](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/3591510/2b8f0f630a3cca05fbfbd6ddb2063dfa69476a1c/page_bg_raw.jpg) | Studio Ginestra | Eco-futurist key art: white towers, a monorail, a glass dome, wind turbines and water. Use it for palette only; it is too busy as a layout model. |
| 11 | `frutiger-aero/images/frutiger-aero-vista-flip3d-desktop.jpg` | [Are.na block 2348799](https://www.are.na/block/2348799) | Microsoft | Vista Flip 3D. Glass windows over the aurora wallpaper, with blue-to-lime light streaks. The canonical Aero look. |
| 12 | `frutiger-aero/images/frutiger-aero-vista-window-chrome.png` | [Are.na block 2348806](https://www.are.na/block/2348806) | Microsoft | Aero window frames: a translucent blue title bar, a thin white inner highlight and a red close button. The recipe for glass panels. Small image (351 px). |
| 13 | `frutiger-aero/images/frutiger-aero-vista-aurora-wallpaper.jpg` | [Are.na block 3590272](https://www.are.na/block/3590272) (via oswallpapers.com) | Microsoft (file name matches Vista's `img24`) | The aurora gradient from teal `#096772` to lime `#CDD438`. A source for a soft emissive horizon band, used sparingly. |
| 14 | `frutiger-aero/images/frutiger-aero-vista-beta-grass-wallpaper.jpg` | [Are.na block 2348757](https://www.are.na/block/2348757) | Microsoft | A shallow-focus grass macro, one of CARI's named motifs. Bokeh and backlit green suggest a soft depth-of-field on the floor edge. |
| 15 | `frutiger-aero/images/frutiger-aero-vista-office-2007-packaging.png` | [Are.na block 19395298](https://www.are.na/block/19395298) | Microsoft | Curved, glossy, colour-coded packaging. Shows how one sweeping highlight carries the gloss. |
| 16 | `frutiger-aero/images/frutiger-aero-frutiger-myriad-segoe-specimen.jpg` | [Are.na block 2348768](https://www.are.na/block/2348768) | Typefaces: Linotype/Monotype (Frutiger), Adobe (Myriad), Microsoft (Segoe) | Side-by-side humanist sans. Open apertures, upright stress and friendly but neutral forms are the target for the UI font. |
| 17 | `frutiger-aero/images/frutiger-aero-glass-orb-render.png` | [Are.na block 6017165](https://www.are.na/block/6017165) | Unknown (uncredited on Are.na) | The textbook glass orb: a top specular cap, a bright caustic at the bottom and a coloured contact glow. The target for network nodes. |
| 18 | `frutiger-aero/images/frutiger-aero-cern-universe-of-particles.jpg` | [Are.na block 2348779](https://www.are.na/block/2348779) | CERN; design by Atelier Brückner (2010), per CARI's caption | Glowing spheres in a deep blue room with light rings on the floor. **The model for the network view at night**: nodes as lit orbs, selection as a floor ring. |
| 19 | `frutiger-aero/images/gen-x-soft-club-underworld-beaucoup-fish.jpg` | [Are.na block 2356619](https://www.are.na/block/2356619) | Underworld and their label (cover reads "Underworld, Beaucoup Fish") | A flat ultramarine `#245B8E` field, one glowing ring and tiny lowercase type. Soft Club restraint, and a selection ring. |
| 20 | `frutiger-aero/images/gen-x-soft-club-tin-tin-out-lake-pier.jpg` | [Are.na block 2363346](https://www.are.na/block/2363346) | © 1999 Virgin Records Ltd. Printed credits: design by Stylorouge, photography by Simon Fowler | A still lake with a white pier and a hazy horizon `#A6D3E2` over deep blue `#243F82`. Tiny lowercase credits set straight into the image. A model for horizon fog. |
| 21 | `frutiger-aero/images/gen-x-soft-club-schiller-zeitgeist-clock.jpg` | [Are.na block 2356625](https://www.are.na/block/2356625) | Schiller and their label (not verified) | A rounded-square icon with a soft blurred clock on blue, and small spaced caps. A model for the timeline and app icon. |
| 22 | `frutiger-aero/images/gen-x-soft-club-interior-view-egg.jpg` | [Are.na block 2356626](https://www.are.na/block/2356626) | *Interior View* 14 "blind design" (publisher not verified) | A frosted pale egg `#D5E1DB` on paper grey. The calmest possible translucent form. A model for panel backgrounds. |
| 23 | `frutiger-aero/images/gen-x-soft-club-basinski-watermusic-clear-cd.jpg` | [Are.na block 2448933](https://www.are.na/block/2448933) | William Basinski. Disc text reads "© 2000 2062" | A clear jewel case and an iridescent CD with tiny lowercase type. Iridescence as a subtle sheen, not a rainbow. |
| 24 | `frutiger-aero/images/gen-x-soft-club-clearer-than-ever-candles.jpg` | [Are.na block 2769181](https://www.are.na/block/2769181) | Unknown maker ("Clearer than ever / Candle 0015*0017") | Coloured liquid in clear glass. A direct material reference for agents as tinted transmission with a coloured core. |
| 25 | `frutiger-aero/images/gen-x-soft-club-aqua-gallery-interior.jpg` | [Are.na block 2356598](https://www.are.na/block/2356598) | Unknown (book scan) | A pale aqua `#8AC8E0` room lit from a skylight, sterile and organic. A palette for a calm empty-state background. |
| 26 | `frutiger-aero/images/gen-x-soft-club-bronson-horizon.jpg` | [Are.na block 2769178](https://www.are.na/block/2769178) | Unknown ("bronson") | A blurred horizon in lilac `#898BBE`, sand `#B57250` and a white band. A warm secondary accent and a model for horizontal motion blur. |
| 27 | `frutiger-aero/images/gen-x-soft-club-olive-extra-virgin-droplets.jpg` | [Are.na block 2356655](https://www.are.na/block/2356655) | Olive (band) and their label (not verified) | Chrome liquid droplets on a warm gradient. Bubble and droplet shading done tastefully. |
| 28 | `frutiger-aero/images/gen-x-soft-club-national-white-appliance.jpg` | [Are.na block 2396621](https://www.are.na/block/2396621) | National (Matsushita) | White plastic with one frosted translucent band. The "sterile and organic" product language for the diorama base and chrome. |
| 29 | `frutiger-aero/images/scene-soap-bubble-iridescence.jpg` | [Commons: Soap bubble sky](https://commons.wikimedia.org/wiki/File:Soap_bubble_sky.jpg) | Brocken Inaglory, CC BY-SA 3.0 | Real thin-film colour: magenta, gold and cyan bands that are strongest near the edge, with the centre nearly clear. Tune bubble iridescence against it. |
| 30 | `frutiger-aero/images/scene-pool-water-caustics.jpg` | [Commons: Water ripples in a swimming pool](https://commons.wikimedia.org/wiki/File:Water_ripples_in_a_swimming_pool,_Beir%C3%A3,_Portugal_julesvernex2.jpg) | Jules Verne Times Two, CC BY-SA 4.0 | Caustic network scale and contrast for a water rim or a tile overlay. |
| 31 | `frutiger-aero/images/scene-cumulus-blue-sky.jpg` | [Commons: White Cumulus Clouds against Blue Sky (2)](https://commons.wikimedia.org/wiki/File:White_Cumulus_Clouds_against_Blue_Sky_(2).jpg) | Lance Vanlewen, CC BY-SA 4.0 | Cloud density and gradient for drei `<Clouds>`: deep zenith blue fading to pale near the horizon. |

## 4. Design language for Terrarium

**Principle: an Aero world inside a Soft Club frame.** The 3D scene gets gloss, glass and daylight. The UI gets frosted glass, small type and lots of space. Text never gets effects. The grid view is "day". The network view may use a "deep" variant modelled on the CERN room (#18) and the Underworld cover (#19).

### Palette

| Token | Hex | Use |
|---|---|---|
| `sky-zenith` | `#3396F4` | Top of the sky gradient (sampled from #1) |
| `sky-horizon` | `#D4EAFE` | Horizon, fog colour, app background behind panels |
| `aqua` | `#86CAF5` | Water, links, timeline fill |
| `aqua-deep` | `#2A8BE0` | Primary button gradient bottom, active link |
| `tile` / `tile-alt` | `#EAF4FB` / `#D3E6F6` | Floor checker |
| `grout` | `#FFFFFF` | Gaps between tiles (the base shows through) |
| `grass` | `#78C86C` | Optional island rim only |
| `deep` | `#245B8E` | Network-view background (sampled from #19) |
| `deep-night` | `#0E2A47` | Network-view fog and bottom of its gradient |
| `mist` | `#D5E1DB` | Frosted panel tint (sampled from #22) |
| `ink` | `#12314F` | Primary text: navy, not black |
| `ink-muted` | `#5B7A94` | Secondary text |
| `sand` | `#B57250` | Rare warm accent, such as the playhead (from #26) |

**Agent candy set** (for agents with no `color` of their own): `#FF9A4D` `#FF7FA8` `#4FC3F7` `#A8E063` `#B39DFF` `#FFD54F`. These are a pastel spread like Frutiger Space's Webiies.

### Sky, light and fog (three.js)

- **Sky.** Use a large back-sided sphere with a vertical gradient from `sky-zenith` to `sky-horizon`, and optionally a few drei `<Clouds>` far below and behind the diorama. A gradient dome is calmer and easier to control than the physical `<Sky>`. If you use `<Sky>`, low `turbidity` (about 2) and `rayleigh` (about 0.5 to 1) keep it clean blue.
- **Fog.** Use linear fog in `sky-horizon`, starting near `2 × extent` and ending near `6 × extent`, so the diorama floats in haze as in #2 and #20. In the deep variant, fog to `deep-night`.
- **Lights.**
  - `hemisphereLight`: sky `#D4EAFE`, ground `#EAF4FB`, intensity about 1. This gives blue fill, never black shadows.
  - One warm-white sun, `#FFF6E5`, intensity about 2, kept high.
  - Shadows: drei `<ContactShadows>` tinted `#2A5C8A` at opacity about 0.35, instead of hard shadow maps under figures.
- **Reflections.** All gloss depends on something to reflect. Use `<Environment resolution={256} frames={1}>` with a few `<Lightformer>` panels: a large white rect overhead, an aqua ring, and a warm rect for the sun. This gives the specular "cap" of #17 without downloading an HDR.

### Materials

- **Floor tiles.** Glazed ceramic: `MeshPhysicalMaterial` with `roughness 0.3`, `clearcoat 1`, `clearcoatRoughness 0.08`, alternating `tile` and `tile-alt`. Make the base slab white, or frosted (`transmission 0.5`, `roughness 0.4`, `thickness 0.5`, colour `#CDEBF7`), so the gaps read as white grout (#1, #28). Keep the grid exactly as it is; only the surface changes.
- **Agents.** Translucent jelly, as in #1, #6 and #24:
  - `MeshPhysicalMaterial` with `transmission 0.6`, `thickness 0.6`, `roughness 0.15`, `ior 1.4` and `clearcoat 1`.
  - Set `attenuationColor` to the agent's colour with `attenuationDistance ≈ 0.5`, so colour deepens with thickness.
  - Swap the 7-sided low-poly cylinder and icosahedron for a smooth capsule body and sphere head, and drop `flatShading`.
  - Speaking: raise `emissiveIntensity` slightly, from a dim inner glow.
- **Network nodes.** Glass orbs (#17, #18):
  - Outer shell: `transmission 1`, `roughness 0.05`, `thickness 1`, `iridescence 0.35`, `iridescenceIOR 1.3`, `iridescenceThicknessMinimum 100`, `iridescenceThicknessMaximum 400`.
  - Inside: a small emissive core in the agent's colour (`toneMapped={false}`, intensity above 1) so selective bloom picks out only the cores.
  - Selection: a white emissive floor or equator ring, as in #18 and #19, replacing today's lavender torus.
- **Edges.** Hairlines in `aqua` at about 0.3 opacity. Active conversation links in `aqua-deep` with a slight emissive lift.

### Water, bubbles and particles

- **Water rim (optional).** A thin water plane or moat around the diorama: `MeshPhysicalMaterial` with colour `aqua`, `roughness 0.05`, `transmission 0.4`, and a slowly scrolling normal map for ripples. A caustics texture (#30) projected faintly onto the near tiles is a cheap win.
- **Bubbles are events, not decoration.**
  - When an agent starts speaking, 3 to 5 small iridescent bubbles rise from its head and pop. Use drei `<Instances>` or one instanced mesh, with transmission 1 and iridescence 1 (tune against #29).
  - Ambient: at most about 20 slow bubbles, or drei `<Sparkles>` (count about 30, speed 0.2, size about 2, opacity 0.5, white).
- **Clouds.** About 3 drei `<Cloud>` banks below the island's horizon line, with speed 0 or close to it.

### Typography

- **UI and in-scene labels:** [**Selawik**](https://fontsource.org/fonts/selawik) (`@fontsource/selawik`, OFL-1.1). It is Microsoft's open-source replacement for Segoe UI. Its README notes it lacks Segoe's kerning. [GitHub](https://github.com/microsoft/Selawik)
- **Alternatives:** [Source Sans 3](https://fontsource.org/fonts/source-sans-3) (OFL-1.1, an Adobe humanist sans close to Myriad in spirit) and [Fira Sans](https://fontsource.org/fonts/fira-sans) (OFL-1.1).
- **Rounded display, rarely:** [M PLUS Rounded 1c](https://fontsource.org/fonts/m-plus-rounded-1c) (OFL-1.1), for the run title only, echoing Frutiger Space's rounded UI.
- **Licensing.** Frutiger, Myriad and Segoe themselves are proprietary (#16 shows the three side by side). Use a stand-in.
- **Settings.** Two weights (400 and 600). Sizes 12.5, 13 and 15 px as today. Soft Club lowercase for small labels (#19, #20). Keep the current troika `?url` import pattern for in-scene `<Text>`.

### UI chrome

- **Glass panels.**
  - Float the right panel 12 px in from the edges over the sky instead of docking it as a hard column, as in #5 and #6.
  - CSS: `background: rgb(255 255 255 / 0.55)`, `backdrop-filter: blur(20px) saturate(1.4)`, a 1 px border in `rgb(255 255 255 / 0.7)`, `box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.9), 0 8px 32px rgb(18 49 79 / 0.12)`, radius 14 px.
  - That inset top line is the whole "Aero" gloss on chrome (#12). Add nothing else.
- **Aqua buttons.**
  - Only **one** per surface, the Play/Pause pill: a vertical gradient from `#6CC4F5` to `aqua-deep`, a top-half white gloss (`linear-gradient(rgb(255 255 255 / 0.7), transparent 50%)`), a 1 px `#1E6FB8` border and a white glyph.
  - Everything else is a ghost button that gains a frosted tint on hover, as Frutiger Space does with its single green "Done" (#6).
- **Timeline.**
  - A glass tube (#2's boost meter) with a liquid `aqua` fill gradient and a 1 px highlight stripe.
  - The playhead is a small glass bead in `sand` or white.
  - Mark events with short vertical **ticks**, not dots.
- **Speech bubbles.**
  - White at about 0.94 opacity, radius 0.1, `ink` text, a short tail, and a 1 px `#BFE0F5` outline (an outer RoundedBox slightly larger than the bubble).
  - Small and plain, as in #1 and #7. No gradient on the bubble.
- **Transcript.** Each line is a dialogue card as in #9. Show the speaker name in the agent's colour as text, and mark the current line with a frosted highlight row.

**Honoring the Linear/Obsidian taste.** Hierarchy comes from type weight, size and space, not ornament.

- **No status dots or bullet indicators.** Show live, paused or speaking state with a word in `ink-muted` ("Live", "Paused") or a change in icon shape. The agent's own glow in the scene is the speaking indicator.
- **No "·" separators.** Separate metadata with spacing (the current `.meta { gap: 14px }` is right) or with columns.
- **Effects stay in the scene.** Gloss lives in 3D, glass is used once for the panels, and type is always flat.
- **One accent.** Aqua is the only accent. Sand appears only on the playhead.

### Motion

- **UI timing.** 160 to 240 ms, ease-out. The panel opens and bubbles appear with scale 0.94→1 plus fade. Bubbles close faster than they open.
- **Scene.**
  - drei `<Float>` (low intensity) only on network nodes.
  - Agents keep their current hop and bob.
  - Bubbles rise about 0.3 units/s.
  - Clouds are static or drift extremely slowly.
  - The camera follow lerp stays as it is.
- **Reduced motion.** Honor `prefers-reduced-motion`: turn off Float, ambient bubbles and cloud drift.
- **Never** spin, pulse continuously, or animate anything nobody caused.

### What to avoid (kitsch)

- Lens flares, swooshes and aurora wallpapers behind text, even though #13 is canonical.
- Dolphins, fish, butterflies or decorative bubbles that don't stand for a sim event (compare the key art, #10).
- Gloss on every button, bevels, reflections under text, or rainbow iridescence at full strength.
- More than one saturated accent. Grass green across the floor (#3 shows how loud it gets).
- Halftone or hexagon overlays everywhere. Rounded "bubble" fonts in body text.
- Low contrast. Keep `ink` on frosted white at WCAG AA or better, and test panels over the brightest sky.

## 5. three.js and drei techniques

I checked these against the installed `three@0.187.0` and `@react-three/drei@10.7.9`, and against current docs on Context7.

1. **`MeshPhysicalMaterial`**: `transmission`, `thickness`, `ior`, `attenuationColor`, `attenuationDistance`, `clearcoat`, `clearcoatRoughness`, `iridescence`, `iridescenceIOR`, `sheen`, `dispersion`. **Gotcha:** in r187, `iridescenceThicknessRange` is deprecated in favour of `iridescenceThicknessMinimum` and `iridescenceThicknessMaximum` (defaults 100 and 400; confirmed in `node_modules/three/src/materials/MeshPhysicalMaterial.js`). [three.js docs](https://github.com/mrdoob/three.js/blob/dev/docs/pages/MeshPhysicalMaterial.html)
2. **drei `<Environment>` with `<Lightformer>`**:
   - `Environment` props: `frames`, `resolution`, `background`, `blur`, `environmentIntensity`.
   - `Lightformer` props: `form` (`circle`, `ring`, `rect`, `plane`, `box`), `intensity`, `color`, `scale`, `target`.
   - Presets download HDRs from `raw.githack.com` (`core/useEnvironment.js`), so prefer Lightformers for an offline local viewer.
3. **drei `<MeshTransmissionMaterial>`**: `thickness`, `chromaticAberration` (default 0.03), `anisotropicBlur`, `distortion`, `samples` (6), `resolution`, `backside`, `transmissionSampler`. Each instance renders its own buffer unless `transmissionSampler` is set. Use it for at most one hero object, and use the built-in physical transmission for many agents. [drei docs](https://github.com/pmndrs/drei/blob/v10.7.9/docs/shaders/mesh-transmission-material.mdx)
4. **drei `<Clouds>` and `<Cloud>`**: `seed`, `segments`, `bounds`, `volume`, `speed`, `fade`, `opacity`, `color`; on `<Clouds>`, `limit` and `texture`. **Gotcha:** the default texture loads from `rawcdn.githack.com` (`core/Cloud.js`), so pass a local `texture`. [drei docs](https://github.com/pmndrs/drei/blob/v10.7.9/docs/staging/cloud.mdx)
5. **drei `<Sky>`**: `sunPosition`, `turbidity`, `rayleigh`, `mieCoefficient`, `mieDirectionalG`. Use it if you want a physical sky instead of the gradient dome.
6. **drei `<Sparkles>`** (`count`, `speed`, `opacity`, `color`, `size`, `scale`, `noise`) and **`<Instances>`** for event bubbles.
7. **drei `<ContactShadows>`**: `opacity`, `scale`, `blur`, `far`, `resolution`, `color`, `frames={1}` for static floors.
8. **drei `<Float>`**: gentle bob on network nodes.
9. **Selective bloom.**
   - Use `@react-three/postprocessing` (latest 3.2.2; peers `@react-three/fiber >=9.7.0`, `three >=0.156`, `postprocessing ^6.36`). It is not installed yet.
   - Example: `<EffectComposer><Bloom mipmapBlur luminanceThreshold={1} intensity={0.6} /></EffectComposer>`.
   - Only materials with `toneMapped={false}` and values above 1 glow, so the glow stays limited to orb cores and the selection ring. [react-postprocessing: Bloom](https://github.com/pmndrs/react-postprocessing/blob/master/docs/effects/bloom.mdx)
10. **Scene basics.** `<color attach="background">` and `<fog attach="fog" args={[color, near, far]} />`. On the CSS side, `backdrop-filter` on the glass panels.

## 6. Sound

### Source and license: 効果音ラボ (Sound Effect Lab), soundeffect-lab.info

Terms are from the site's own [利用規約 (terms)](https://soundeffect-lab.info/agreement/) and [FAQ](https://soundeffect-lab.info/faq/). The terms page shows no last-updated date.

- **Use.** Free for individuals, companies and public bodies, including commercial use: "商用利用無料".
- **Credit.** Not required: "クレジット表記不要（禁止ではなく任意）", optional and not prohibited. If you credit, write "効果音ラボ" or, in English, "Sound Effect Lab" (FAQ).
- **Redistribution.** Prohibited: "再配布禁止". Redistribution includes:
  - apps that play the sounds freely (sampler or sound-collection apps);
  - bundling them as default assets in creation tools;
  - free asset packs;
  - distributing modified files.

  Modifying and converting the files (for example to OGG) is fine for your own use.
- **Open source and GitHub.** The FAQ answers this directly. Publishing an app on GitHub with the raw files exposed, as operation sounds, is "問題ございません" (no problem) and is not treated as redistribution. The site asks that you take steps to hide the files where you can, and to check first that the program isn't itself a sound collection. So **shipping a few UI sounds inside `viewer/` is allowed**. A loose folder of picks under `docs/` is closer to a sound collection, so it should stay out of git.
- **Other prohibitions.** Adult content, illegal use, sound trademarks, and use as **AI training data**.

**I did not download any files.** The site's `robots.txt` has `Disallow: /*.mp3$` for `ClaudeBot`, `GPTBot`, `ChatGPT-User` and other AI agents. HTML pages are not blocked, so I read the category and search pages to pick sounds. `frutiger-aero/sounds/` exists but is empty; download the files below from each category page in a browser. The current `.gitignore` covers only `docs/research/*/images/`, so add `docs/research/*/sounds/` before saving them there.

### Picks

I chose these from the site's titles and descriptions without listening to them, so audition each before adopting it. Category pages: [ボタン・システム音](https://soundeffect-lab.info/sound/button/), [演出・アニメ](https://soundeffect-lab.info/sound/anime/), [生活](https://soundeffect-lab.info/sound/various/), [環境音](https://soundeffect-lab.info/sound/environment/).

| Moment | File (category page) | Site description | Why |
|---|---|---|---|
| UI click | `decision34.mp3` (button) | ポン。柔らかい音: "pon", soft | A soft, rounded click that won't tire over hundreds of clicks |
| Toggle (mute, view, follow) | `decision6.mp3` (button) | 控えめの電子音: understated electronic tone | Quiet and neutral, in the Soft Club register |
| Scrub or hover tick | `cursor1.mp3` (button) | クセの少ない電子音: electronic tone with little character | The most neutral cursor tick; use it very quietly |
| Timeline play | `decision16.mp3` (button) | ガラスのような音: glass-like | Glass is the Aero material, so the main control sounds like it |
| Timeline pause | `cancel4.mp3` (button) | ヒュッ: a short, soft "hyu" | Lighter and falling, the counterpart to play |
| Speech bubble appears | `water-drop1.mp3` (various) | ピッ。一滴の涙: a single drop | Water and bubble imagery, short enough to repeat |
| Agent changes state | `kira2.mp3` (anime) | 一瞬だけ光る: glints for an instant | A brief sparkle matched to the emissive glow change |
| Live mode connected | `shine5.mp3` (anime) | 透明感ある輝き: sparkle with a sense of transparency | A "clear" chime that reads as success without fanfare |
| Live mode reconnected | `gauge-recovery3.mp3` (button) | 控えめな音: understated "recovery" | Restoring state, kept low-key |
| Live mode lost or error | `beep5.mp3` (button) | 短め: short beep | The only alert sound. Short, never looped |
| Ambient: water | `creek1.mp3` (environment) | 小川のせせらぎ: babbling brook | A neutral water bed under the diorama |
| Ambient: sea (alternative) | `wave4.mp3` (environment) | 静かな海: quiet sea | Softer, more Soft Club alternative to the creek |
| Ambient: bubbles | `water-bukubuku1.mp3` (various) | フラスコの中の液体が泡立つ: liquid bubbling in a flask | Layer very low under the network view |
| Ambient: chime accent | `furin1.mp3` (various) | 風鈴: wind chime | An occasional random accent, every 40 to 90 s, never looped |

### Playing them in the viewer

- **Unlock after a gesture.** Create one `AudioContext` lazily, and call `resume()` on it in the first `pointerdown` or `keydown`. Browsers block audio until the user interacts, so never start the ambient bed on load. See [MDN: Autoplay guide](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Autoplay).
- **Load.** `fetch` → `decodeAudioData` into a small cache. Importing the files with Vite's `?url` gives hashed file names, which partly meets the site's request to hide raw files.
- **Mix.** Use separate `GainNode`s for UI (default about 0.35) and ambient (default about 0.12, with a 2 s fade in and out through `linearRampToValueAtTime`). Loop the ambient bed with `AudioBufferSourceNode.loop = true`. `HTMLAudioElement` also works for the loop, but use Web Audio for the overlapping one-shots.
- **Controls.**
  - One mute toggle in the timeline bar, plus an "ambient" switch in settings, both saved to `localStorage`.
  - Defaults: UI sounds on, ambient off.
  - Show the mute state with the icon shape, not a dot.
- **Restraint.**
  - Play the bubble and state sounds only at normal playback speed, never while scrubbing.
  - Throttle each sound to about one per 400 ms.
  - Pitch-vary one-shots by ±3% (`playbackRate`) so repeated pops don't sound mechanical.
