import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/", "-v"],
    cwd="D:/OTT-Content-Project/OTT-content-aggregator-api",
    capture_output=True,
    text=True,
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print(f"\nReturn code: {result.returncode}")

# Count passed/failed
stdout = result.stdout
passed = stdout.count("PASSED")
failed = stdout.count("FAILED")
error = stdout.count("ERROR")
print(f"\nPassed: {passed}, Failed: {failed}, Error: {error}")
