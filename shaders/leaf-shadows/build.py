#!/usr/bin/env python3
"""Builds the sun shadow programs of LARP_PRO_LEAF_SHADOWS=1 (README.md).

They are those of `shaders/replace` and `shaders/native-replace` once more, with LARP_PRO_LEAVES (`sun_leaf_alpha.hlsli`) and else the options the usual
ones are built with.

  build.py            writes classic/*.dxil, native/*.dxil and native/finer/*.dxil
  build.py --check    compiles all of them and compares
DXC names the compiler, as for the other builds.
"""
import concurrent.futures, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
SHADERS = HERE.parent
OPTIONS = ["-nologo", "-T", "cs_6_6", "-E", "main", "-HV", "2021", "-O3", "-Qstrip_reflect", "-D", "LARP_PRO_LEAVES=1"]


def dxc():
    if os.environ.get("DXC"):
        return os.environ["DXC"]
    found = sorted(pathlib.Path(r"C:\Program Files (x86)\Windows Kits\10\bin").glob("*/x64/dxc.exe"))
    return str(found[-1]) if found else "dxc"


def jobs():
    """(output, source, for the native version)"""
    usual, native = SHADERS / "replace", SHADERS / "native-replace"
    for source in sorted(usual.glob("*.compute.hlsl")):
        if "sun_leaf_commits(" not in source.read_text(encoding="utf-8"):
            continue
        name = source.name.replace(".hlsl", ".dxil")
        yield HERE / "classic" / name, source, False
        # (As `crates/larp-pack/build.rs`: a source of native-replace stands for the one of the same name.)
        own = native / source.name
        yield HERE / "native" / name, own if own.is_file() else source, True
    for source in sorted((native / "finer").glob("*.compute.hlsl")):
        yield HERE / "native" / "finer" / source.name.replace(".hlsl", ".dxil"), source, True


def compiled(job, compiler, scratch):
    to, source, native = job
    include = [source.parent, SHADERS / "native-replace", SHADERS / "replace"] if native else [SHADERS / "replace"]
    options, text = OPTIONS, source.read_text(encoding="utf-8").splitlines()
    if native:
        options = OPTIONS + ["-D", "LARP_SUN_BLOCK=1"]
        # (What counts rays for the classic version's log: `crates/larp-pack/build.rs` leaves it out as well.)
        kept = [l for l in text if not (l.lstrip().startswith("rt_counts.") or "rt_counts : register(u252" in l)]
        if kept != text:
            source = scratch / source.name
            source.write_text("\n".join(kept) + "\n", encoding="utf-8", newline="\n")
    out = scratch / "-".join(to.relative_to(HERE).parts)
    run = subprocess.run([compiler, *options, *(x for i in include for x in ("-I", str(i))), str(source), "-Fo", str(out)], capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(f"{to.relative_to(HERE)}:\n{run.stderr}")
    return to, out.read_bytes()


def main():
    check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] and not check:
        raise SystemExit(__doc__)
    wrong = []
    with tempfile.TemporaryDirectory() as scratch, concurrent.futures.ThreadPoolExecutor(6) as pool:
        all_jobs = list(jobs())
        for to, code in pool.map(lambda j: compiled(j, dxc(), pathlib.Path(scratch)), all_jobs):
            if check:
                if not to.is_file() or to.read_bytes() != code:
                    wrong.append(str(to.relative_to(HERE)))
            else:
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_bytes(code)
    there = {p for folder in ("classic", "native") for p in (HERE / folder).rglob("*.dxil")}
    wrong += [f"{p.relative_to(HERE)}: no source" for p in sorted(there - {j[0] for j in all_jobs})]
    if wrong:
        raise SystemExit("not as built:\n" + "\n".join(wrong))
    print(f"{len(all_jobs)} programs {'are as built' if check else 'written'}")


if __name__ == "__main__":
    main()
