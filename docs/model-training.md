# Train the experimental English wake phrase model

[English guide](../README.md) · [Japanese guide](../README.ja.md)

The Windows executable uses SAPI. The development source on `main` also supports a local logistic regression classifier using [openWakeWord](https://github.com/dscripka/openWakeWord) features. **Retrain the classifier for the English phrase “Hey Skydive” before using it.** A classifier trained on Japanese speech is unsuitable even when the interface is set to Japanese.

## Prepare and train

Set up the [Windows development environment](../README.md#development). Check the licenses for the upstream models and speech synthesizer. Use an English (US) SAPI synthesis voice and verify that the training script uses English wake phrases and English near misses. Changing the display language alone does not change training audio.

Run from the repository root. Training overwrites `local/hey_skydive_en.npz`. The English detector leaves older Japanese weights in `local/hey_skydive.npz` unused.

```powershell
python -m pip install -e ".[dev,ai]"
python tools/fetch_models.py
python tools/train.py
```

The fetch script verifies SHA-256 hashes for two ONNX feature extraction models from openWakeWord v0.5.1. Training uses synthetic speech with gain variation and added noise. It needs no microphone. The feature extractor processes 16 kHz mono audio in 80 ms blocks. The classifier uses 16 frames of features and stores its weights and bias locally. Keep model files out of version control and release packages.

## Interpret the results

For each of three speaking rates held out of training, `positive` counts target utterances detected at normal sensitivity and `false` counts non-target samples that triggered detection. The synthetic voice and phrases overlap with training. Treat these counts as a regression check. Evaluate missed activations with new speakers and false triggers during extended background audio before drawing conclusions about real-world accuracy.

## Try the classifier

Run `python -m heyskydive --paused` from source. Select openWakeWord and a microphone that supports 16 kHz, save and resume. Use **Type** for initial tests to avoid automatically starting a screen and audio sharing session. Switch back to SAPI and save before returning to the packaged executable.
