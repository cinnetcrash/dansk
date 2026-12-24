# Dansk

Danish course for Turkish speakers, built as a single-page phone app.

- 36 units (A1, A2, B1 / Prøve i Dansk 2), 154 lessons, 586 words, 285 sentences
- Exercises: flashcards, multiple choice, listening, matching, sentence building, typing
- Spaced repetition, daily goal, streak; progress is stored in the browser (`localStorage`)
- Recorded Danish audio, one mp3 per unit (`audio/`), generated with Piper `da_DK-talesyntese-medium`

Live: https://cinnetcrash.github.io/dansk/

## Rebuilding audio

Course content lives in `index.html` (`UNITS`). After editing it, export the items to `tts/items.json`
and run `tts/build_audio.py` with a Python environment that has `piper-tts`; the Piper voice model
(`da_DK-talesyntese-medium.onnx`) goes in `tts/` and is not tracked.
