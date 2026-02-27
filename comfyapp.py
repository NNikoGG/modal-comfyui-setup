import os
import subprocess
from pathlib import Path
import modal

vol = modal.Volume.from_name("hf-hub-cache", create_if_missing=True)

def download_models():
    import os
    import subprocess
    from huggingface_hub import hf_hub_download

    # --- 1. Wan 2.2 Split Files (HF - Fast) ---
    repo_id_wan = "Comfy-Org/Wan_2.2_ComfyUI_Repackaged"

    # A. Diffusion Models
    for filename in [
        "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors",
        "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors"
    ]:
        path = hf_hub_download(
            repo_id=repo_id_wan,
            filename=f"split_files/diffusion_models/{filename}",
            cache_dir="/cache",
        )
        subprocess.run(
            f"ln -s {path} /root/comfy/ComfyUI/models/diffusion_models/{filename}",
            shell=True,
            check=True,
        )

    # B. Text Encoder (Wan)
    umt5_file = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
    umt5_path = hf_hub_download(
        repo_id=repo_id_wan,
        filename=f"split_files/text_encoders/{umt5_file}",
        cache_dir="/cache",
    )
    subprocess.run(
        f"ln -s {umt5_path} /root/comfy/ComfyUI/models/text_encoders/{umt5_file}",
        shell=True,
        check=True,
    )

    # C. VAEs (Wan)
    for filename in ["wan_2.1_vae.safetensors", "wan2.2_vae.safetensors"]:
        path = hf_hub_download(
            repo_id=repo_id_wan,
            filename=f"split_files/vae/{filename}",
            cache_dir="/cache",
        )
        subprocess.run(
            f"ln -s {path} /root/comfy/ComfyUI/models/vae/{filename}",
            shell=True,
            check=True,
        )

    # --- 2. Qwen Split Files ---
    # A. Diffusion Model
    qwen_diff_path = hf_hub_download(
        repo_id="Comfy-Org/Qwen-Image-Edit_ComfyUI",
        filename="split_files/diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors",
        cache_dir="/cache",
    )
    subprocess.run(
        f"ln -s {qwen_diff_path} /root/comfy/ComfyUI/models/diffusion_models/qwen_image_edit_2511_fp8mixed.safetensors",
        shell=True,
        check=True,
    )

    # B. Text Encoder (Qwen 2.5 VL 7B)
    qwen_clip_path = hf_hub_download(
        repo_id="Comfy-Org/Qwen-Image_ComfyUI",
        filename="split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors",
        cache_dir="/cache",
    )
    subprocess.run(
        f"ln -s {qwen_clip_path} /root/comfy/ComfyUI/models/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors",
        shell=True,
        check=True,
    )

    # C. VAE (Qwen Image VAE)
    qwen_vae_path = hf_hub_download(
        repo_id="Comfy-Org/Qwen-Image_ComfyUI",
        filename="split_files/vae/qwen_image_vae.safetensors",
        cache_dir="/cache",
    )
    subprocess.run(
        f"ln -s {qwen_vae_path} /root/comfy/ComfyUI/models/vae/qwen_image_vae.safetensors",
        shell=True,
        check=True,
    )

    # --- 3. Qwen Image Edit Rapid AIO ---
    qwen_aio_path = hf_hub_download(
        repo_id="Phr00t/Qwen-Image-Edit-Rapid-AIO",
        filename="v23/Qwen-Rapid-AIO-SFW-v23.safetensors", 
        cache_dir="/cache",
    )
    subprocess.run(
        f"ln -s {qwen_aio_path} /root/comfy/ComfyUI/models/checkpoints/Qwen-Rapid-AIO-v23.safetensors",
        shell=True,
        check=True,
    )

    # --- 4. Civitai LoRAs ---
    civitai_token = os.environ.get("CIVITAI_TOKEN")
    
    loras = [
        # Example format for adding your own LoRAs:
        # {"id": "123456", "filename": "example_style_lora.safetensors"},
    ]

    for lora in loras:
        download_url = f"https://civitai.com/api/download/models/{lora['id']}"
        if civitai_token:
            download_url += f"?token={civitai_token}"
            
        print(f"Downloading LoRA: {lora['filename']}...")
        
        if not os.path.exists(f"/cache/{lora['filename']}"):
            subprocess.run(
                f"wget -O /cache/{lora['filename']} '{download_url}'",
                shell=True,
                check=True,
            )
            
        subprocess.run(
            f"ln -s /cache/{lora['filename']} /root/comfy/ComfyUI/models/loras/{lora['filename']}",
            shell=True,
            check=True,
        )


image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git", "wget", "ffmpeg", "libgl1", "libglib2.0-0") 
    .uv_pip_install("fastapi[standard]==0.115.4", "comfy-cli==1.5.3", "boto3")
    .run_commands("comfy --skip-prompt install --fast-deps --nvidia")
    # Add custom nodes and their dependencies
    .run_commands(
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite",
        "cd /root/comfy/ComfyUI/custom_nodes/ComfyUI-VideoHelperSuite && pip install -r requirements.txt",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/Kijai/ComfyUI-WanVideoWrapper",
        "cd /root/comfy/ComfyUI/custom_nodes/ComfyUI-WanVideoWrapper && pip install -r requirements.txt",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/Fannovel16/ComfyUI-Frame-Interpolation",
        "cd /root/comfy/ComfyUI/custom_nodes/ComfyUI-Frame-Interpolation && pip install -r requirements-no-cupy.txt",
        "pip install cupy-cuda12x",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/fofr/ComfyUI-fofr-toolkit",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/pythongosssss/ComfyUI-Custom-Scripts",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/rgthree/rgthree-comfy",
        "cd /root/comfy/ComfyUI/custom_nodes/rgthree-comfy && pip install -r requirements.txt",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/kijai/ComfyUI-KJNodes",
        "cd /root/comfy/ComfyUI/custom_nodes/ComfyUI-KJNodes && pip install -r requirements.txt",
        "pip install sageattention",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/1038lab/ComfyUI-RMBG",
        "cd /root/comfy/ComfyUI/custom_nodes/ComfyUI-RMBG && pip install -r requirements.txt",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/lquesada/ComfyUI-Inpaint-CropAndStitch",
        "cd /root/comfy/ComfyUI/custom_nodes && git clone https://github.com/cubiq/ComfyUI_Essentials",
        "cd /root/comfy/ComfyUI/custom_nodes/ComfyUI_Essentials && pip install -r requirements.txt",
    )
    .run_commands("comfy node install --fast-deps was-ns@3.0.1")
    .uv_pip_install("huggingface-hub", "transformers>=4.40.0")
    .run_function(
        download_models,
        volumes={"/cache": vol},
        secrets=[modal.Secret.from_name("civitai")], 
    )
)

app = modal.App(name="comfyui-app", image=image)

@app.function(
    max_containers=1,
    # Adjust the GPU to your needs (e.g., "A100", "L40S" etc.)
    gpu="L40S", 
    volumes={"/cache": vol},
)
@modal.concurrent(max_inputs=10)
@modal.web_server(8000, startup_timeout=60)
def ui():
    subprocess.run("comfy launch -- --listen 0.0.0.0 --port 8000", shell=True)