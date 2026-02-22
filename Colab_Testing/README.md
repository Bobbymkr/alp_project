# ALP - Colab Testing Environment

This folder contains the complete, ready-to-upload backend codebase to run the GPU-accelerated Learning Processor Pipeline in Google Colab.

## Instructions

1. **Upload this entire `Colab_Testing` folder** to your Google Drive (`MyDrive/Colab_Testing`).
2. Inside Google Drive, right-click `alp_GPU_testing.ipynb` and select **Open with > Google Colaboratory**.
3. In Colab, go to **Runtime > Change runtime type** and ensure **T4 GPU** is selected.
4. Run the first cell to mount your Google Drive.
5. The notebook will automatically extract `alp_backend.zip`, install Ollama, start the local models, and run your fact extraction tests.

### How to Apply Updates

If you receive a new `alp_backend.zip` with bug fixes:

1. Replace the `alp_backend.zip` file in your Google Drive's `Colab_Testing` folder.
2. In Colab, go to **Runtime > Restart session**.
3. Re-run the extraction cell (`!unzip ...`) and the setup script (`!bash colab_setup.sh`) to apply the changes to the runtime.

*Note: The `alp_backend.zip` is a lightweight, pre-packaged snapshot of the Python backend (without the heavy node_modules or .git folders) ensuring a fast 5-second upload.*
