import zipfile, pathlib, hashlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
INCLUDE=["README.md","LICENSE","RESULTS_SUMMARY.md","SPEC_FREEZE.md","NOVELTY_REVIEW.md",
"UNIT_TEST_REPORT.md","pyproject.toml","paper/paper.pdf","paper/paper.tex","figures/fig1.pdf",
"figures/fig1.png","results/summary.json","results/manual_audit.json","data/samples.json",
"src/amo_android_compat/core.py","src/amo_android_compat/cli.py","src/amo_android_compat/__init__.py",
"scripts/fetch.py","scripts/sample_fetch.py","scripts/analyze.py","scripts/verify_all.py",
"scripts/build_figures.py","scripts/build_paper_pdf.py","scripts/build_unit_report.py",
"scripts/package_release.py","scripts/drive_upload.py","tests/test_core.py",
"handoff/final-review-r1/BRIEF.md","review/FINAL_VERDICT_R1.md"]
def build():
    out=ROOT/"release/P103_RELEASE.zip"; out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for rel in INCLUDE:
            zi=zipfile.ZipInfo(rel,date_time=(2026,12,25,0,0,0))
            zi.compress_type=zipfile.ZIP_DEFLATED; zi.external_attr=0o644<<16
            z.writestr(zi,(ROOT/rel).read_bytes())
    data=out.read_bytes(); sha=hashlib.sha256(data).hexdigest()
    (ROOT/"release/RELEASE_INFO.txt").write_text(
        f"P103_RELEASE.zip entries={len(INCLUDE)} bytes={len(data)} sha256={sha}\n")
    print(len(INCLUDE),len(data),sha)
    return sha
if __name__=="__main__":
    a=build(); b=build(); print("identical",a==b)
