import os;os.environ['PYTORCH_CUDA_ALLOC_CONF']='expandable_segments:True'
import subprocess,sys,time,os
subprocess.run([sys.executable,'-m','pip','install','-q','-U','diffusers','transformers','accelerate','safetensors','huggingface_hub','gguf','ftfy','bitsandbytes','peft','imageio-ffmpeg'],check=True)
import torch;from diffusers import ZImagePipeline,ZImageTransformer2DModel,BitsAndBytesConfig;t0=time.time();C="/tmp/hf"
tr=ZImageTransformer2DModel.from_pretrained('Tongyi-MAI/Z-Image-Turbo',subfolder='transformer',quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.bfloat16),torch_dtype=torch.bfloat16,cache_dir=C)
p=ZImagePipeline.from_pretrained('Tongyi-MAI/Z-Image-Turbo',transformer=tr,torch_dtype=torch.bfloat16,cache_dir=C);p.enable_model_cpu_offload();p.vae.enable_tiling();print('loaded',flush=True)

T=["Northern European, fair skin","Mediterranean, light olive skin","Latin American, tan skin","South Asian, brown skin","West African, deep dark skin"];B={"slim":"slim, narrow build","avg":"average build","big":"heavyset, broad build"}
TOP=["white","heather grey","navy blue","burgundy","forest green","black"];BOT=["dark blue slim jeans","black slim trousers","khaki chinos","grey slim jeans"];SH=["white sneakers","black sneakers","brown leather shoes"];n=0
for s in(1,2):
 for sx,w in(("f","woman"),("m","man")):
  for t,tt in enumerate(T):
   for b,bb in B.items():
    n+=1
    if time.time()-t0>9000:break
    age=[27,38,52][(t+len(b)+s)%3]
    q=f"Full-length studio photograph of one {age} year old {tt} {w}, {bb}, standing upright and facing the camera straight on in an A-pose: both arms straight and held out to the sides at 40 degrees away from the body, clear gap between arms and torso, open relaxed hands with palms facing down, legs straight and shoulder-width apart with a clear gap between them. Wearing a plain {TOP[(n*5)%6]} crew-neck short-sleeve t-shirt, {BOT[n%4]} and {SH[n%3]}. Neutral face, short tidy hair kept off the shoulders. The entire body is visible from above the head to below the shoes, with empty space around it. Seamless plain light grey background, soft even light, sharp natural photo, realistic skin, 50mm lens."
    for hh,ww in((1280,896),(1152,800),(1088,736)):
     try:
      p(q,height=hh,width=ww,num_inference_steps=9,guidance_scale=0.0,generator=torch.Generator("cpu").manual_seed(s*100+n)).images[0].save(f"/kaggle/working/{sx}{t+1}_{b}_{s}.jpg",quality=95);print(sx,t,b,s,hh,time.time()-t0,flush=True);break
     except torch.OutOfMemoryError as e:
      print("too big",hh,flush=True);torch.cuda.empty_cache()
