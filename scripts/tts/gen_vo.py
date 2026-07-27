"""Generate the demo voiceover with microsoft/VibeVoice-1.5B."""
import json, os, sys, time
import torch
from vibevoice.modular.modeling_vibevoice_inference import (
    VibeVoiceForConditionalGenerationInference,
)
from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor

MODEL = "microsoft/VibeVoice-1.5B"
VOICE = "voice.wav"
OUT = "vo"
os.makedirs(OUT, exist_ok=True)

lines = json.load(open("narration.json", encoding="utf-8"))

print("loading processor…", flush=True)
processor = VibeVoiceProcessor.from_pretrained(MODEL)
print("loading model…", flush=True)
model = None
for kw in (
    {"torch_dtype": torch.bfloat16, "device_map": "cuda"},
    {"torch_dtype": torch.bfloat16},
    {},
):
    try:
        model = VibeVoiceForConditionalGenerationInference.from_pretrained(MODEL, **kw)
        print("loaded with", list(kw), flush=True)
        break
    except TypeError as e:  # noqa: PERF203
        print("retry, load kwargs rejected:", e, flush=True)
if model is None:
    sys.exit("could not load VibeVoice model")
model = model.to("cuda", dtype=torch.bfloat16)
model.eval()
try:
    model.set_ddpm_inference_steps(num_steps=10)
except Exception as e:  # noqa: BLE001
    print("ddpm step config skipped:", e, flush=True)

for item in lines:
    dst = os.path.join(OUT, f"{item['id']}.wav")
    if os.path.exists(dst):
        print("skip", dst, flush=True)
        continue
    t0 = time.time()
    script = f"Speaker 1: {item['text']}"
    inputs = processor(
        text=[script],
        voice_samples=[[VOICE]],
        padding=True,
        return_tensors="pt",
    )
    inputs = {k: (v.to("cuda") if hasattr(v, "to") else v) for k, v in inputs.items()}
    with torch.no_grad():
        out = model.generate(
            **inputs,
            tokenizer=processor.tokenizer,
            cfg_scale=1.3,
            max_new_tokens=None,
            verbose=False,
        )
    processor.save_audio(out.speech_outputs[0], output_path=dst)
    print(f"{item['id']} -> {dst}  ({time.time()-t0:.1f}s)", flush=True)

print("DONE", flush=True)
