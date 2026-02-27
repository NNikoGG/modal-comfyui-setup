# ComfyUI on Modal

A serverless ComfyUI deployment on [Modal](https://modal.com), pre-loaded with **Wan 2.2** image-to-video models, **Qwen Image Edit**, a curated set of custom nodes, and optional Civitai LoRA support. The entire stack runs on an L40S GPU and spins up on demand — you only pay while it's running.

---

## Table of Contents

- [Overview](#overview)
- [Models Included](#models-included)
- [Custom Nodes](#custom-nodes)
- [Prerequisites](#prerequisites)
- [Setup](#setup)
  - [1. Install the Modal CLI](#1-install-the-modal-cli)
  - [2. Create the Civitai Secret](#2-create-the-civitai-secret)
  - [3. (Optional) Add LoRAs](#3-optional-add-loras)
  - [4. Configure the GPU](#4-configure-the-gpu)
- [Deploying](#deploying)
- [Accessing the UI](#accessing-the-ui)
- [How It Works](#how-it-works)
  - [Persistent Volume Cache](#persistent-volume-cache)
  - [Model Symlinking](#model-symlinking)
  - [Concurrency](#concurrency)
- [Cost Considerations](#cost-considerations)
- [Customization](#customization)
  - [Swapping the GPU](#swapping-the-gpu)
  - [Adding Custom Nodes](#adding-custom-nodes)
  - [Adding LoRAs from Civitai](#adding-loras-from-civitai)
- [Troubleshooting](#troubleshooting)

---

## Overview

This project uses Modal's serverless GPU infrastructure to run a full ComfyUI instance accessible via a web browser. Rather than managing a persistent VM, Modal spins up a container only when needed, with all model weights stored in a persistent `modal.Volume` so they don't need to be re-downloaded on every cold start.

The deployment includes:

- A **Debian Slim** container image with ComfyUI, FFmpeg, and all required system dependencies
- Wan 2.2 I2V (image-to-video) models in FP8 precision
- Qwen Image Edit and Qwen Image VAE
- A collection of essential custom nodes for video, masking, interpolation, and more
- Optional Civitai LoRA downloads authenticated via a Modal Secret

---

## Models Included

### Wan 2.2 (Image-to-Video)

Downloaded from `Comfy-Org/Wan_2.2_ComfyUI_Repackaged` on Hugging Face.

| Type            | Filename                                           |
| --------------- | -------------------------------------------------- |
| Diffusion Model | `wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` |
| Diffusion Model | `wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors`  |
| Text Encoder    | `umt5_xxl_fp8_e4m3fn_scaled.safetensors`           |
| VAE             | `wan_2.1_vae.safetensors`                          |
| VAE             | `wan2.2_vae.safetensors`                           |

### Qwen Image Edit

Downloaded from `Comfy-Org/Qwen-Image-Edit_ComfyUI` and `Comfy-Org/Qwen-Image_ComfyUI`.

| Type            | Filename                                    |
| --------------- | ------------------------------------------- |
| Diffusion Model | `qwen_image_edit_2511_fp8mixed.safetensors` |
| Text Encoder    | `qwen_2.5_vl_7b_fp8_scaled.safetensors`     |
| VAE             | `qwen_image_vae.safetensors`                |

### Qwen Image Edit Rapid AIO

Downloaded from `Phr00t/Qwen-Image-Edit-Rapid-AIO` — an all-in-one checkpoint for faster Qwen-based image editing.

| Type       | Filename                               |
| ---------- | -------------------------------------- |
| Checkpoint | `Qwen-Rapid-AIO-v23.safetensors` (v23) |

---

## Custom Nodes

| Node                                                                                       | Purpose                                              |
| ------------------------------------------------------------------------------------------ | ---------------------------------------------------- |
| [ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite)        | Video loading, saving, and processing utilities      |
| [ComfyUI-WanVideoWrapper](https://github.com/Kijai/ComfyUI-WanVideoWrapper)                | Wan model wrappers and samplers                      |
| [ComfyUI-Frame-Interpolation](https://github.com/Fannovel16/ComfyUI-Frame-Interpolation)   | RIFE/FILM frame interpolation with CUPY acceleration |
| [ComfyUI-fofr-toolkit](https://github.com/fofr/ComfyUI-fofr-toolkit)                       | Handy utility nodes                                  |
| [ComfyUI-Custom-Scripts](https://github.com/pythongosssss/ComfyUI-Custom-Scripts)          | UI enhancements and quality-of-life scripts          |
| [rgthree-comfy](https://github.com/rgthree/rgthree-comfy)                                  | Node grouping, fast muter, and reroute utilities     |
| [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes)                                | Masking, conditioning, and general utility nodes     |
| [ComfyUI-RMBG](https://github.com/1038lab/ComfyUI-RMBG)                                    | Background removal                                   |
| [ComfyUI-Inpaint-CropAndStitch](https://github.com/lquesada/ComfyUI-Inpaint-CropAndStitch) | Smart crop-and-stitch inpainting                     |
| [ComfyUI_Essentials](https://github.com/cubiq/ComfyUI_Essentials)                          | Essential nodes for image manipulation               |
| [was-node-suite (WAS-NS)](https://github.com/WASasquatch/was-node-suite-comfyui)           | Extensive utility node suite (v3.0.1)                |

`sageattention` is also installed as a pip package for faster attention computation.

---

## Prerequisites

- A [Modal](https://modal.com) account (free tier available)
- Python 3.8+ on your local machine
- `pip install modal` installed locally
- A [Civitai](https://civitai.com) account and API token (only required if downloading LoRAs)

---

## Setup

### 1. Install the Modal CLI

```bash
pip install modal
modal setup
```

`modal setup` will open a browser window and authenticate your local machine. Your credentials are stored in `~/.modal.toml`.

### 2. Create the Civitai Secret

Even if you don't plan to use Civitai LoRAs right away, the code references a Modal Secret named `civitai`. You need to create it to avoid a deployment error.

Go to the [Modal Secrets dashboard](https://modal.com/secrets) and create a new secret named **`civitai`** with the following key:

| Key             | Value                  |
| --------------- | ---------------------- |
| `CIVITAI_TOKEN` | Your Civitai API token |

To get your Civitai API token:

1. Log in to [civitai.com](https://civitai.com)
2. Click your profile icon → **Account Settings**
3. Scroll to the **API Keys** section
4. Click **Add API key**, give it a name, and copy the generated key

If you don't have a Civitai account and don't plan to use LoRAs, you can create the secret with a placeholder value — downloads will simply not be authenticated (public models will still work).

### 3. (Optional) Add LoRAs

To pre-download LoRAs from Civitai into your volume, edit the `loras` list inside `download_models()`:

```python
loras = [
    {"id": "123456", "filename": "my_style_lora.safetensors"},
    {"id": "789012", "filename": "another_lora.safetensors"},
]
```

The `id` field is the **model version ID** from the Civitai URL. For example, for a URL like `https://civitai.com/models/123456`, the ID is `123456`. You can also find it directly in the download URL from the Civitai model page — click the download button and copy the numeric ID from the URL: `https://civitai.com/api/download/models/YOUR_ID`.

LoRAs are cached in the persistent volume at `/cache/<filename>` and symlinked into ComfyUI's `loras` folder, so they survive container restarts without re-downloading.

### 4. Configure the GPU

The default GPU is `L40S`. This is a solid choice for running Wan 2.2 14B FP8 models. You can change it by editing the `gpu=` parameter in the `@app.function` decorator:

```python
@app.function(
    gpu="L40S",   # change to "A100", "A10", "H100", etc.
    ...
)
```

See Modal's [GPU pricing page](https://modal.com/pricing) for available options and rates.

---

## Deploying

To deploy the app (build the image, download models, and publish the endpoint):

```bash
modal deploy app.py
```

The first deploy will take **15–30 minutes** as it builds the Docker image, installs all packages, clones custom node repos, and downloads several large model files. Subsequent deploys are much faster because the volume cache persists and unchanged image layers are reused.

To run it temporarily (without permanently deploying):

```bash
modal run app.py
```

---

## Accessing the UI

After deploying, Modal will print a URL like:

```
https://<your-username>--comfyui-app-ui.modal.run
```

Open this URL in your browser to access the full ComfyUI interface. The container starts on the first request and shuts down after a period of inactivity (`max_containers=1` ensures only one instance runs at a time).

You can also find the URL at any time in the [Modal Apps dashboard](https://modal.com/apps).

---

## How It Works

### Persistent Volume Cache

A `modal.Volume` named `hf-hub-cache` is mounted at `/cache` during the image build phase. The `hf_hub_download` function saves model files here using Hugging Face's standard blob cache structure. This means:

- Models are downloaded **once**, on the first deploy.
- Subsequent deploys skip downloading if the files already exist in the cache.
- The volume is also mounted at runtime (`/cache` in the `ui` function) so the symlinks remain valid.

> **Warning:** If you delete the `hf-hub-cache` volume, all cached models will be lost and will need to be re-downloaded on the next deploy. If you recreate a volume with the same name, you must redeploy the app — Modal identifies volumes by an internal UUID, not just their name.

### Model Symlinking

Rather than copying large model files into ComfyUI's model directories (which would bloat the container image), the `download_models` function creates **symlinks** from ComfyUI's expected paths into the volume cache. For example:

```
/root/comfy/ComfyUI/models/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors
  → /cache/models--Comfy-Org--Wan_2.2_ComfyUI_Repackaged/blobs/<hash>
```

This keeps the container image lean while making all models immediately available to ComfyUI.

### Concurrency

The `@modal.concurrent(max_inputs=10)` decorator allows up to 10 simultaneous requests to the same container instance. Since ComfyUI handles its own queue internally, this prevents Modal from spinning up additional containers while ComfyUI is already processing.

---

## Cost Considerations

Modal bills by the second for GPU usage. With `max_containers=1` and the default L40S:

- The container starts **on first browser request** and runs while the UI is in use.
- It shuts down automatically after inactivity (Modal's default idle timeout applies).
- You are **not charged** while the container is idle or shut down.

To keep costs low, close the browser tab when you're done and verify the container stops in the [Modal dashboard](https://modal.com/apps).

---

## Customization

### Swapping the GPU

Edit the `gpu=` field in `@app.function`. Recommended options for these model sizes:

| GPU    | Notes                                           |
| ------ | ----------------------------------------------- |
| `A10`  | Budget option, slower for 14B models            |
| `L40S` | Default — good balance of VRAM (48 GB) and cost |
| `A100` | Faster, higher cost                             |
| `H100` | Fastest, highest cost                           |

### Adding Custom Nodes

Add `git clone` and `pip install` commands to the `.run_commands(...)` chain in the `image` definition:

```python
.run_commands(
    "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/author/MyCustomNode",
    "cd /root/comfy/ComfyUI/custom_nodes/MyCustomNode && pip install -r requirements.txt",
)
```

Rebuild and redeploy with `modal deploy app.py` after making changes.

### Adding LoRAs from Civitai

1. Find the model on [civitai.com](https://civitai.com).
2. Click the download button and note the model version ID from the URL.
3. Add an entry to the `loras` list in `download_models()`:

```python
loras = [
    {"id": "1234567", "filename": "descriptive_name.safetensors"},
]
```

4. Redeploy with `modal deploy app.py`. The LoRA will be cached in the volume and symlinked into ComfyUI's `loras` folder, where it will appear in the LoRA picker.

---

## Troubleshooting

**The UI doesn't load / times out on first visit**
The container may still be starting up. Wait 30–60 seconds and refresh. The `startup_timeout=60` in `@modal.web_server` allows up to 60 seconds for ComfyUI to boot.

**"Symlink already exists" errors during build**
This can happen if a deploy was interrupted mid-way. Clear the affected symlinks by running a Modal shell:

```bash
modal shell app.py::ui
```

Then manually remove the broken symlink and redeploy.

**Models not appearing in ComfyUI**
Verify the volume is correctly mounted. In the Modal shell, check that symlinks resolve:

```bash
ls -la /root/comfy/ComfyUI/models/diffusion_models/
```

If symlinks point to non-existent paths, the cache volume may need to be repopulated — delete the affected files from `/cache` and redeploy.

**Civitai LoRA download fails with 401**
Your `CIVITAI_TOKEN` secret is missing or incorrect. Verify it in the [Modal Secrets dashboard](https://modal.com/secrets). Some models also require you to accept terms on the Civitai website before the API token grants download access — visit the model page and accept any agreements.

**Out of VRAM errors**
Switch to a GPU with more VRAM (e.g., `A100` for 80 GB) or use a smaller/more quantized model variant.
