# ML dataset build + training + model registry refresh (Windows PowerShell).
# Requires: pip install -r ml/requirements.txt
python ml/build_dataset.py
if ($LASTEXITCODE -ne 0) { exit 1 }
python ml/train.py
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "Model artifacts written to ml/artifacts (metadata.json, evaluation_report.json, model.joblib)."
Write-Host "Restart the backend (or call POST /api/v1/predictions later) to register the model version."
