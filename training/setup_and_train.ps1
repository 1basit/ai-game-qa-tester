# One-step setup + training on a Windows PC with an NVIDIA GPU (started by TRAIN.bat).
#
#  1. checks the NVIDIA driver (nvidia-smi)
#  2. finds Python 3.12 (offers to install it with winget if missing)
#  3. creates training\.venv and installs PyTorch with CUDA + Ultralytics (first run only)
#  4. checks that PyTorch can see the GPU
#  5. no labelled data yet  -> practice run (3 epochs on a generated dataset)
#     labelled data present -> real training on training\datasets\clipping
#
# Extra arguments are passed to train.py, e.g.  TRAIN.bat --epochs 150 --model yolov8m.pt

$ErrorActionPreference = "Stop"
$TrainDir = $PSScriptRoot
$Venv = Join-Path $TrainDir ".venv"
$Py = Join-Path $Venv "Scripts\python.exe"
$TorchIndex = "https://download.pytorch.org/whl/cu126"

function Step($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Fail($msg) { Write-Host ""; Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }

Step "1/5 NVIDIA driver"
if (-not (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) {
    Fail "nvidia-smi not found. Install the latest NVIDIA driver (GeForce Experience or nvidia.com/drivers), restart, run again."
}
& nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader

Step "2/5 Python 3.12"
$HavePy = $false
try { & py -3.12 --version; if ($LASTEXITCODE -eq 0) { $HavePy = $true } } catch { }
if (-not $HavePy) {
    Write-Host "Python 3.12 not found. Installing it with winget (you will be asked to accept its terms)..."
    winget install -e --id Python.Python.3.12
    try { & py -3.12 --version; if ($LASTEXITCODE -eq 0) { $HavePy = $true } } catch { }
    if (-not $HavePy) { Fail "Python 3.12 is still not available. Install it from python.org (tick 'Add to PATH'), then run again." }
}

Step "3/5 Packages (first run downloads about 3 GB; later runs skip this)"
if (-not (Test-Path $Py)) { & py -3.12 -m venv $Venv }
& $Py -m pip install --upgrade pip --quiet
& $Py -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing PyTorch with CUDA..."
    & $Py -m pip install --upgrade torch torchvision --index-url $TorchIndex
    if ($LASTEXITCODE -ne 0) { Fail "PyTorch install failed (check the internet connection)." }
}
& $Py -c "import ultralytics" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $Py -m pip install "ultralytics>=8.3,<9"
    if ($LASTEXITCODE -ne 0) { Fail "Ultralytics install failed." }
}

Step "4/5 GPU check"
& $Py -c "import torch; ok=torch.cuda.is_available(); print('CUDA available:', ok); print('GPU:', torch.cuda.get_device_name(0) if ok else '-')"
& $Py -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)"
if ($LASTEXITCODE -ne 0) { Fail "PyTorch cannot see the GPU. Update the NVIDIA driver, restart, and run again." }

Step "5/5 Training"
$TrainArgs = @($args)
$HaveData = Test-Path (Join-Path $TrainDir "datasets\clipping\raw")
if ($TrainArgs.Count -eq 0 -and -not $HaveData) {
    Write-Host "No labelled data in training\datasets\clipping\raw yet -> PRACTICE run to prove the setup works."
    $TrainArgs = @("--practice")
}
& $Py (Join-Path $TrainDir "train.py") @TrainArgs
if ($LASTEXITCODE -ne 0) { Fail "Training stopped with an error (see the messages above)." }
Write-Host ""
Write-Host "Done. Results: training\runs\   Trained model: training\models\" -ForegroundColor Green
