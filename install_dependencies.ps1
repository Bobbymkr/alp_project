# Install Dependencies for Embedding Generation Test
# Run this script in PowerShell: .\install_dependencies.ps1

Write-Host "Checking and installing dependencies for embedding generation test..." -ForegroundColor Cyan

# Check what's already installed
Write-Host "`n[CHECK] Checking existing installations..." -ForegroundColor Yellow

# Check TensorFlow
Write-Host "Checking TensorFlow..." -ForegroundColor Gray
$tfCheck = python -c "import tensorflow as tf; print(tf.__version__)" 2>&1
$tfInstalled = $LASTEXITCODE -eq 0

# Check Keras
Write-Host "Checking Keras..." -ForegroundColor Gray
$kerasCheck = python -c "import keras; print(keras.__version__)" 2>&1
$kerasInstalled = $LASTEXITCODE -eq 0

# Check tf-keras
Write-Host "Checking tf-keras..." -ForegroundColor Gray
$tfkerasCheck = python -c "import tf_keras; print('Available')" 2>&1
$tfkerasInstalled = $LASTEXITCODE -eq 0

# Check sentence-transformers
Write-Host "Checking sentence-transformers..." -ForegroundColor Gray
$stCheck = python -c "from sentence_transformers import SentenceTransformer; print('Available')" 2>&1
$stInstalled = $LASTEXITCODE -eq 0

# Display current status
Write-Host "`nCurrent Status:" -ForegroundColor Cyan
if ($tfInstalled) {
    Write-Host "  [OK] TensorFlow: $tfCheck" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] TensorFlow" -ForegroundColor Red
}

if ($kerasInstalled) {
    Write-Host "  [OK] Keras: $kerasCheck" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] Keras" -ForegroundColor Red
}

if ($tfkerasInstalled) {
    Write-Host "  [OK] tf-keras: Available" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] tf-keras" -ForegroundColor Red
}

if ($stInstalled) {
    Write-Host "  [OK] sentence-transformers: Available" -ForegroundColor Green
} else {
    Write-Host "  [MISSING] sentence-transformers" -ForegroundColor Red
}

# Install missing dependencies
Write-Host "`n[INSTALL] Installing missing dependencies..." -ForegroundColor Yellow

# Step 1: Install TensorFlow (if not already installed)
if (-not $tfInstalled) {
    Write-Host "`n[1/3] Installing TensorFlow..." -ForegroundColor Yellow
    $tfResult = pip install tensorflow --quiet 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] TensorFlow installed" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] TensorFlow installation failed" -ForegroundColor Red
    }
} else {
    Write-Host "`n[SKIP] TensorFlow already installed" -ForegroundColor Gray
}

# Step 2: Upgrade/Install Keras
if (-not $kerasInstalled) {
    Write-Host "`n[2/3] Installing Keras..." -ForegroundColor Yellow
    $kerasResult = pip install keras --upgrade --quiet 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Keras installed" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] Keras installation failed" -ForegroundColor Red
    }
} else {
    Write-Host "`n[2/3] Upgrading Keras (if needed)..." -ForegroundColor Yellow
    $kerasResult = pip install keras --upgrade --quiet 2>&1
    Write-Host "[OK] Keras check complete" -ForegroundColor Green
}

# Step 3: Install tf-keras for backwards compatibility
if (-not $tfkerasInstalled) {
    Write-Host "`n[3/3] Installing tf-keras (for Keras 3 compatibility)..." -ForegroundColor Yellow
    $tfkerasResult = pip install tf-keras --quiet 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] tf-keras installed" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] tf-keras installation failed" -ForegroundColor Red
    }
} else {
    Write-Host "`n[SKIP] tf-keras already installed" -ForegroundColor Gray
}

# Final Verification
Write-Host "`n[VERIFY] Final verification..." -ForegroundColor Yellow

# Re-check everything
$allGood = $true

# Check TensorFlow
$tfFinalCheck = python -c "import tensorflow as tf; print(tf.__version__)" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] TensorFlow: $tfFinalCheck" -ForegroundColor Green
} else {
    Write-Host "[ERROR] TensorFlow not available" -ForegroundColor Red
    $allGood = $false
}

# Check Keras
$kerasFinalCheck = python -c "import keras; print(keras.__version__)" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Keras: $kerasFinalCheck" -ForegroundColor Green
} else {
    Write-Host "[ERROR] Keras not available" -ForegroundColor Red
    $allGood = $false
}

# Check tf-keras
$tfkerasFinalCheck = python -c "import tf_keras; print('Available')" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] tf-keras: Available" -ForegroundColor Green
} else {
    Write-Host "[WARNING] tf-keras not available (may not be critical)" -ForegroundColor Yellow
}

# Check sentence-transformers
$stFinalCheck = python -c "from sentence_transformers import SentenceTransformer; print('Available')" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] sentence-transformers: Available" -ForegroundColor Green
} else {
    Write-Host "[WARNING] sentence-transformers may still have issues" -ForegroundColor Yellow
    Write-Host "  Error: $stFinalCheck" -ForegroundColor Gray
    $allGood = $false
}

# Summary
Write-Host "`n" + ("=" * 60) -ForegroundColor Cyan
if ($allGood) {
    Write-Host "[SUCCESS] All critical dependencies are available!" -ForegroundColor Green
    Write-Host "You can now run: python test_embedding_with_chunks.py" -ForegroundColor Cyan
} else {
    Write-Host "[WARNING] Some dependencies may need attention" -ForegroundColor Yellow
    Write-Host "You can still try running: python test_embedding_with_chunks.py" -ForegroundColor Cyan
    Write-Host "The test will show which features work and which don't." -ForegroundColor Gray
}
Write-Host ("=" * 60) -ForegroundColor Cyan

Write-Host "`nInstallation complete! You can now run: python test_embedding_with_chunks.py" -ForegroundColor Cyan

