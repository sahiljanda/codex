# Brew a Beast — animated short (1080x1920, 30 fps, 54.3 s)

Roblox-style 3D, drawn and animated entirely in code. Every frame is a pure function of time.

- `src/rbx.js` the parts kit: studs, neon, R6 avatars, blocky beasts, the Brewborn
- `src/rscenes.js` the 13 scenes; `src/film.js` cuts, whip-pans, captions, loop
- `audio/score.py` music, sound effects and the mix (-14 LUFS); `audio/build_vo.py` places the narration
- `./make.sh` rebuilds everything; `./make.sh --audio-only` just the sound
- `src/index.html` (served over http) plays the film in a browser: click to play, arrow keys to step

## Credits / licences
- Voice and one creature sound: ElevenLabs, made on a **Free** plan (Free output needs attribution and is not licensed for commercial use).
- Piano: Salamander Grand Piano by Alexander Holm. Strings and harp: tonejs-instruments, CC-BY 3.0.
- Font: Luckiest Guy (Apache-2.0). three.js (MIT). Everything else is original code.
