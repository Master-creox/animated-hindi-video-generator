# Provider setup — FB-style AI quality (step-by-step)

Sach pehle: offline demo ke drawn scenes FB wale AI cartoon jaise
nahi honge. Asli FB quality ke liye AI image/clip provider chahiye.
Neeche 4 raaste hain, sabse free se sabse paid tak. **Key hamesha
tumhari, limit bhi tumhari** — generator kisi agent ki quota nahi
khata.

Har raaste me character prompt lock + ek hi seed (default 42) har
beat me jaata hai, taaki host har scene me ek jaisa dikhe. AI image
par overlay text generator khud lagata hai (gold panel), aur image
par Ken Burns zoom motion hota hai. Moving clip mile to wahi
1080x1920 me normalize hokar lagta hai.

Pehle ek baar ye kar lo (laptop par, repo folder ke andar):

```powershell
copy .env.example .env
notepad .env
```

`.env` git-ignored hai. **Key kabhi chat, GitHub ya screenshot me
mat bhejo.**

---

## Raasta 1 — Pollinations (FREE, key bhi nahi) ⭐ abhi try karo

Koi signup nahi, koi key nahi. Bas command chalao:

```powershell
python -m generator --topic "Subah jaldi uthna" --field motivation --ai-images pollinations --voice edge
```

(`--voice edge` ke liye ek baar `pip install edge-tts`.)

**Limit sach:** free tier me **1 image har 45 second** (per internet
connection/IP), image par chhota Pollinations logo, size ~768px
area me simta hua (generator upscale karta hai, halki softness
rahegi). 8 beats = lagbhag **6-8 minute** ek video. Generator limit
aane par khud ruk kar retry karta hai, tumhe kuch nahi karna.

**Quality sach (live test, Dec 2026):** free model (Sana) chhota
model hai — host kabhi sahi cartoon aata hai, kabhi semi-3D ya
photo-jaisa drift ho jata hai, coat ka rang bhi badal sakta hai.
Ye try karne ke liye best hai, roz ke FB upload ke liye Agnes
(Raasta 2) ya Hugging Face (Raasta 3) zyada bharosemand hai.

Logo/limit hatana ho to https://enter.pollinations.ai par free
account banakar key lo aur `.env` me dalo:

```
POLLINATIONS_API_KEY=tumhari_key
```

---

## Raasta 2 — Agnes AI moving clips (FREE trial) ⭐ sabse best free

Ye asli **moving AI clips** deta hai, images nahi. Model
`agnes-video-2.5-flash` abhi **$0 trial price** par hai.

1. https://platform.agnes-ai.com par account banao (card nahi lagta).
2. API key banao aur copy karo.
3. `.env` me dalo:

```
AGNES_API_KEY=tumhari_key
```

4. Video banao:

```powershell
python -m generator --topic "Fake Bank Call" --field cyber-safety --ai-video agnes --voice edge
```

**Limit sach:** $0 price **limited-time promotion** hai, hamesha ka
plan nahi. List price $0.025/second hai — matlab trial khatam ho to
5 second ka clip ~$0.125, 8 beats ka video ~$1. Free key par rate
limit bhi hai (lagbhag 1 video request/minute), to 8 beats me time
lagega. Clip 720P aata hai, generator 1080x1920 bana deta hai.
Bill par nazar rakho — trial khatam hone ki khabar account me
aayegi.

---

## Raasta 3 — Hugging Face FLUX images (sasta, free nahi)

1. https://huggingface.co par account banao.
2. https://huggingface.co/settings/tokens → **New token** →
   fine-grained, **Make calls to Inference Providers** permission.
3. `.env` me dalo:

```
HF_TOKEN=hf_tumhara_token
```

4. Video banao:

```powershell
python -m generator --topic "Subah jaldi uthna" --field motivation --ai-images huggingface --voice edge
```

**Cost sach:** late 2026 se free HF account me **inference credit
nahi milta** — token free hai lekin model chalana free nahi.
Credits kharidne padenge ya PRO ($9/month, $2 credit included).
Default model FLUX.1-schnell sabse sasta hai, lagbhag
**$0.003/image** — 8 beats ka video ~$0.024 (2-3 rupay). Quality
Pollinations se behtar, logo nahi, speed tez.

---

## Raasta 4 — fal.ai / Replicate moving clips (paid, best quality)

Jab paisa lagana ho aur quality sabse upar chahiye:

- **fal.ai:** https://fal.ai/dashboard/keys se key → `.env` me
  `FAL_KEY=...` → command me `--ai-video fal`
- **Replicate:** https://replicate.com/account/api-tokens se token →
  `.env` me `REPLICATE_API_TOKEN=...` → command me
  `--ai-video replicate`

**Cost sach (Dec 2026 ke aas-paas ke rates, badal sakte hain):**
video model per second charge karta hai. Saste model
~$0.015-0.05/second, ache model (Kling type) ~$0.07-0.14/second.
40 second ke video ka matlab **$0.60 se $5.60 tak** — pehle chhota
test karo, model page par current price dekho, phir batch chalao.
Model badalna ho to `.env` me `FAL_VIDEO_MODEL=` /
`REPLICATE_VIDEO_MODEL=` badal do.

---

## Konsa raasta kab?

| Raasta | Paisa | Quality | Speed | Kab |
|---|---|---|---|---|
| Pollinations | ₹0, no key | AI image + zoom, logo | Slow (45s/image) | Aaj hi try |
| Agnes | ₹0 trial (limited) | Asli moving clip | Medium (rate limit) | Roz ke FB video |
| Hugging Face | ~₹2-3/video | AI image + zoom, saaf | Tez | Logo-free images |
| fal / Replicate | $0.6-5.6/video | Best moving clip | Tez | Paisa ho tab |

## Auto mode

`.env` me key dal di aur command me kuch nahi likha, to generator
khud chun leta hai: video me Agnes → fal → Replicate → generic;
image me Hugging Face → generic. Pollinations auto me **nahi**
chalta (slow hai) — use hamesha `--ai-images pollinations` ya
`.env` me `IMAGE_PROVIDER=pollinations` se on karo.

Provider fail ho jaye (limit, network, paisa khatam) to video
rukta nahi — wo beat local animated scene se ban jata hai aur log
me saaf likha aata hai konsi beat provider se bani, konsi local.

## Character ek jaisa rakhna

- Har beat me wahi character description (prompt lock) + wahi seed
  jaata hai. Seed badalna ho: `--seed 7`.
- Phir bhi AI har baar 100% ek jaisa chehra nahi deta — ye har
  provider ki limit hai. Beat kharab aaye to seed badal kar dobara
  chalao.
- Cast chuno: `--cast fb-host1` (black coat + glasses) ya
  `--cast fb-host2` (curly + neon hoodie). Roleplay me guest/villain
  apne prompt lock ke saath aate hain.
