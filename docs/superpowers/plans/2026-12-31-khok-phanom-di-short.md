# Khok Phanom Di Short Implementation Plan

**Goal:** a 1080x1920, 24 fps Thai narrated short of about 90 s, following the approved design.
**Architecture:** one Blender Python file per scene renders PNG frames; narration word timings drive scene length and captions; ffmpeg assembles picture, captions, music and voice.
**Tech stack:** Python 3.13, bpy 5.3 (Cycles CPU), Pillow with Raqm, Prompt font (OFL), numpy, ffmpeg.
**Spec:** `docs/superpowers/specs/2026-12-31-khok-phanom-di-short-design.md`; words and facts: `khok-phanom-di/script.md`.

## Global constraints
- Every scene carries "ภาพจำลอง"; interpretations keep the hedged wording in `narration.txt`.
- The infant's remains are never shown; only the beads and the miniature anvil.
- No stock footage. The voice comes only from the file the owner supplies.

## Render budget (measured on 4 CPU cores, scene 1)
- 1080x1920 at 28 samples: 95 s a frame. Too slow for every frame of a 90 s video.
- 432x768 at 16 samples: 10 s a frame, so about 6 hours for 2,160 frames at 24 fps.
- So: 24 fps, low samples with denoising, reuse of static scenes, and rendering in resumable chunks. Compare one second of upscaled footage with the full-size still before the long run.

## Review focus
- Voice length differs from the estimate: scene lengths follow the audio, never fixed numbers.
- Thai tone marks collide or captions split mid-word: check a contact sheet of every caption.
- Render flicker between frames: fixed seed, compare neighbouring frames.
- Captions under the Shorts buttons: keep text inside the central 880 px and above the lowest 18%.
- Music masks the voice: duck music under speech, check loudness near -14 LUFS.

## Tasks
- [x] 1. Script with sources (`narration.txt`, `script.md`)
- [x] 2. Look test of scene 1 (`scenes/s1_grave.py`, `overlay.py`)
- [ ] 3. Owner approves the script and title, then supplies the voice file
- [ ] 4. `timing.py`: `load_timing(audio, narration) -> list[Scene(start, end, words)]`; test that scenes cover the audio with no gaps and words are in order
- [ ] 5. Scenes 2 to 7, one file each, `render(frame, out)`; check: three stills per scene
- [ ] 6. `audio.py`: synthesised music and effects at the audio's exact length; check: loudness and duration
- [ ] 7. `build.py`: render, caption, assemble; check with ffprobe: 1080x1920, 24 fps, duration equals voice plus tail
- [ ] 8. Watch a contact sheet at 1 fps, fix, deliver the MP4 with title, description and sources
