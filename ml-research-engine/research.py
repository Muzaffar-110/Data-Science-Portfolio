"""User-facing CLI: archived evidence, experiments, reviews and approved offline predictions."""
import sys
if __name__=="__main__":
    if sys.argv[1:2]==["predict"]:
        from adapters.offline import command
        try:
            command(sys.argv[2:])
        except (ValueError,OSError,RuntimeError,KeyError) as exc:
            print(f"STOP: {exc}",file=sys.stderr)
            sys.exit(2)
    else:
        if sys.argv[1:] in (["--help"],["-h"]):
            print("Additional command: predict --work WORK --file APPROVED_INFERENCE.json --output probabilities.csv")
        import runpy
        runpy.run_module("run",run_name="__main__")
