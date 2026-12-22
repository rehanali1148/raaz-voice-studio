"""Command line: `raaz-voice studio`, `raaz-voice generate`, `raaz-voice normalize`."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


def _utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _default_engine() -> str:
    from .backends import available_backends

    return "omnivoice" if "omnivoice" in available_backends() else "demo"


def _studio(args):
    from .engine import Studio
    from .storage import Store

    options = {}
    if args.model_id or args.lora:
        options["omnivoice"] = {k: v for k, v in {"model_id": args.model_id, "lora_adapter": args.lora}.items() if v}
    return Studio(Store(args.data_dir), backend_options=options)


def cmd_studio(args) -> None:
    from .studio.app import launch

    studio = _studio(args)
    engine = args.engine or _default_engine()
    print(f"Raaz Voice Studio · engine: {engine} · data: {studio.store.root}")
    launch(studio, default_engine=engine, host=args.host, port=args.port, share=args.share)


def cmd_generate(args) -> None:
    from .backends import SynthesisParams
    from .engine import StudioSettings

    studio = _studio(args)
    text = Path(args.text_file).read_text(encoding="utf-8") if args.text_file else args.text
    if not text:
        sys.exit("Give --text or --text-file")
    voice_id = None
    if args.voice:
        voice = studio.store.find_voice(args.voice)
        if not voice:
            sys.exit(f"No saved voice called '{args.voice}'")
        voice_id = voice["id"]
    out = Path(args.out)
    settings = StudioSettings(
        engine=args.engine or _default_engine(),
        voice_id=voice_id,
        emotion=args.emotion,
        synthesis=SynthesisParams(speed=args.speed, seed=args.seed, num_step=args.steps, language=args.language or None),
        preset=args.preset,
        output_format="mp3" if out.suffix.lower() == ".mp3" else "wav",
    )
    project = studio.generate(text, settings, progress=lambda f, d: print(f"[{f:4.0%}] {d}"))
    src = studio.output_path(project, "mp3" if out.suffix.lower() == ".mp3" else "wav")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, out)
    shutil.copyfile(studio.output_path(project, "srt"), out.with_suffix(".srt"))
    print(f"Saved {out} and {out.with_suffix('.srt')} ({project['stats']['seconds']} s)")


def cmd_normalize(args) -> None:
    from .normalizer import NormalizeOptions, normalize
    from .storage import Store

    text = Path(args.text_file).read_text(encoding="utf-8") if args.text_file else args.text
    result = normalize(text, NormalizeOptions(english_mode=args.english, number_style=args.numbers),
                       Store(args.data_dir).load_lexicon())
    print(result.text)
    for a, b in result.changes:
        print(f"  {a} -> {b}")
    if result.unknown_english:
        print("  kept as English:", ", ".join(result.unknown_english))


def main(argv: list[str] | None = None) -> None:
    _utf8_console()
    parser = argparse.ArgumentParser(prog="raaz-voice", description="Urdu voice studio")
    parser.add_argument("--data-dir", default=None, help="voices/history folder (default ./studio_data or $RAAZ_VOICE_DATA)")
    parser.add_argument("--model-id", default=None, help="OmniVoice model id or local path (e.g. your fine-tune)")
    parser.add_argument("--lora", default=None, help="OmniVoice LoRA adapter folder")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("studio", help="open the web studio")
    p.add_argument("--engine", choices=["omnivoice", "demo"], default=None)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=7860)
    p.add_argument("--share", action="store_true", help="public gradio.live link (use on Colab)")
    p.set_defaults(func=cmd_studio)

    p = sub.add_parser("generate", help="turn a script into audio")
    p.add_argument("--text")
    p.add_argument("--text-file")
    p.add_argument("--voice", help="saved voice name")
    p.add_argument("--emotion", default="neutral")
    p.add_argument("--engine", choices=["omnivoice", "demo"], default=None)
    p.add_argument("--language", default="ur")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--steps", type=int, default=32)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--preset", default="youtube", choices=["raw", "youtube", "podcast", "audiobook"])
    p.add_argument("--out", default="output.wav")
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("normalize", help="show how text will be read")
    p.add_argument("text", nargs="?")
    p.add_argument("--text-file")
    p.add_argument("--english", choices=["urdu_script", "keep"], default="urdu_script")
    p.add_argument("--numbers", choices=["colloquial", "standard"], default="colloquial")
    p.set_defaults(func=cmd_normalize)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
