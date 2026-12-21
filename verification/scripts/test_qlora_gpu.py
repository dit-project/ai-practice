"""32번 노트북 8절에 실린 QLoRA 코드 형태를 실제 GPU 에서 실행해 본다 (노트북 밖 독립 시험).

- 노트북 본문은 이 코드를 '출력'만 하고 실행하지 않는다 → 실제 4비트 학습 가능 여부를 따로 확인한다.
- 모델: HuggingFaceTB/SmolLM2-135M (LLaMA 구조라 책의 target_modules=['q_proj','v_proj'] 그대로 쓸 수 있다)
- 설정은 책의 코드와 같다: nf4, compute bfloat16, double quant, prepare_model_for_kbit_training, r=8/alpha=16/dropout=0.05
usage: python test_qlora_gpu.py OUT.json
"""
import json, sys, time, tempfile, shutil
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, PeftModel

OUT = sys.argv[1]
MODEL_NAME = 'HuggingFaceTB/SmolLM2-135M'
REV = '93efa2f097d58c2a74874c7e644dbc9b0cee75a2'
res = {'model': MODEL_NAME, 'revision': REV, 'cuda': torch.cuda.is_available()}
assert torch.cuda.is_available(), 'CUDA GPU 가 필요하다'
res['gpu'] = torch.cuda.get_device_name(0)
torch.manual_seed(42)
torch.cuda.reset_peak_memory_stats()

# 1) 4비트 양자화 설정 — 책의 코드 그대로
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type='nf4',
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_use_double_quant=True,
)
# 2) 양자화된 모델 로드
tok = AutoTokenizer.from_pretrained(MODEL_NAME, revision=REV)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, revision=REV, quantization_config=bnb_config, device_map='auto')
res['is_4bit'] = bool(getattr(model, 'is_loaded_in_4bit', False))
res['linear4bit_layers'] = sum(1 for m in model.modules() if m.__class__.__name__ == 'Linear4bit')
# 3) 학습 준비
model = prepare_model_for_kbit_training(model)
# 4) LoRA 적용
lora_config = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, target_modules=['q_proj', 'v_proj'], task_type='CAUSAL_LM')
model = get_peft_model(model, lora_config)
trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
total = sum(p.numel() for p in model.parameters())
res['trainable_params'] = trainable; res['total_params_reported'] = total

texts = ['질문: 재택근무는 몇 회까지 가능한가요?\n답변: 주 2회까지 가능하며 팀장 승인이 필요합니다.',
         '질문: 연차는 며칠인가요?\n답변: 1년 이상 근무하면 연 15일이 부여됩니다.',
         '질문: LoRA는 무엇인가요?\n답변: 작은 행렬 두 개만 학습하는 파인튜닝 방법입니다.',
         '질문: 양자화는 왜 하나요?\n답변: 모델을 작게 만들어 메모리를 아끼기 위해서입니다.'] * 4
batch = tok(texts, return_tensors='pt', padding=True).to(model.device)
labels = batch['input_ids'].clone(); labels[batch['attention_mask'] == 0] = -100
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=2e-4)
model.train()
losses = []
t0 = time.time()
for step in range(30):
    out = model(**batch, labels=labels)
    out.loss.backward(); opt.step(); opt.zero_grad()
    losses.append(round(out.loss.item(), 4))
res['train_seconds'] = round(time.time() - t0, 2)
res['loss_first_last'] = (losses[0], losses[-1]); res['losses'] = losses
res['loss_decreased'] = losses[-1] < losses[0]
res['gpu_peak_alloc_gb'] = round(torch.cuda.max_memory_allocated() / 1024 ** 3, 3)

# 5) 어댑터 저장 → 4비트 베이스에 다시 붙여 같은 출력인지
tmp = tempfile.mkdtemp()
try:
    model.eval()
    probe = tok(['질문: 재택근무는 몇 회까지 가능한가요?\n답변:'], return_tensors='pt').to(model.device)
    with torch.no_grad():
        ref = model(**probe).logits.float()
    model.save_pretrained(tmp)
    import os
    res['adapter_files'] = sorted(os.listdir(tmp))
    base2 = AutoModelForCausalLM.from_pretrained(MODEL_NAME, revision=REV, quantization_config=bnb_config, device_map='auto')
    base2 = prepare_model_for_kbit_training(base2)      # 학습 때와 같은 준비(LayerNorm float32 등)
    base2.eval()
    with torch.no_grad():
        no_adapter = base2(**probe).logits.float()
    loaded = PeftModel.from_pretrained(base2, tmp)
    loaded.eval()
    with torch.no_grad():
        got = loaded(**probe).logits.float()
    diff = (ref - got).abs().max().item()
    res['reload_max_logit_diff'] = diff
    res['adapter_effect_max_logit_diff'] = (ref - no_adapter).abs().max().item()
    res['reload_same'] = diff < 1e-2
    gen = loaded.generate(**probe, max_new_tokens=12, do_sample=False, pad_token_id=tok.pad_token_id)
    res['generation_sample'] = tok.decode(gen[0][probe['input_ids'].shape[1]:], skip_special_tokens=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
import bitsandbytes, peft, transformers
res['versions'] = {'torch': torch.__version__, 'bitsandbytes': bitsandbytes.__version__, 'peft': peft.__version__,
                   'transformers': transformers.__version__}
res['result'] = 'PASS' if (res['is_4bit'] and res['loss_decreased'] and res['reload_same']) else 'FAIL'
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'losses'}, ensure_ascii=False, indent=1))
