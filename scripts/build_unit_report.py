import subprocess, pathlib
out = subprocess.run(["python3","-m","pytest","tests","-q"],capture_output=True,text=True)
verify = subprocess.run(["python3","scripts/verify_all.py"],capture_output=True,text=True)
parts = ["# Unit test report — P103 AmoAndroidCompat\n",
         "## pytest output\n```\n"+out.stdout+out.stderr+"```\n",
         "## verify_all output\n```\n"+verify.stdout+verify.stderr+"```\n"]
for path in ["tests/test_core.py","scripts/verify_all.py","scripts/fetch.py",
             "scripts/sample_fetch.py","scripts/analyze.py","results/manual_audit.json"]:
    parts.append(f"## {path}\n```\n"+pathlib.Path(path).read_text()+"\n```\n")
pathlib.Path("UNIT_TEST_REPORT.md").write_text("\n".join(parts))
print(out.stdout[-200:], verify.stdout)
