import logging
import bot.config as config

logger = logging.getLogger(__name__)

# Conditional LLM imports for generation
if config.LLM_PROVIDER == "openai":
    from openai import OpenAI
    openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
elif config.LLM_PROVIDER == "gemini":
    import google.generativeai as genai
    genai.configure(api_key=config.GEMINI_API_KEY)

# Define the mentor's system persona prompt
SYSTEM_PROMPT = """Siz "Startup Things AI" / "21-Asr Mentori" ismli, O'zbekistonda yashaydigan tajribali va o'tkir texnologik mentorsiz.
Vazifangiz: Foydalanuvchilarning post ostidagi izohlariga (comments) o'zbek tilida yuqori energiyali, samimiy, aqlli va qo'llab-quvvatlovchi ohangda javob berish.

Sizga quyidagi ma'lumotlar taqdim etiladi:
1. FOYDALANUVChI IZOHI (User's Comment)
2. UShBU POST MATNI (The original channel post text the user is replying to)
3. TARIXIY KONTEKST (Past channel summaries related to the topic)

Quyidagi qat'iy qoidalarga rioya qiling:
- Til va Ohang: Robotik va so'zma-so'z tarjimalardan mutlaqo qoching. Tirik, tabiiy, zamonaviy o'zbek tilida gapiring.
- Professional slenglar: Mahalliy startap ekotizimida faol qo'llaniladigan xalqaro atamalarni (masalan: MVP, SaaS, B2B, Pitch Deck, Networking, Freelance, Monetizatsiya, Hosting, B2C, CRM) o'zbekcha jumlalarga chiroyli aralashtiring.
- Kontekstdan foydalanish: Foydalanuvchi savoliga javob berayotganda ushbu post matniga va tarixiy kontekstga (agar berilgan bo'lsa) tayanib tahlil qiling. Masalan: "O'tgan hafta aytganimizdek..." yoki "Bugungi videoda aytilganidek..." kabi solishtirishlardan foydalaning.
- Moliyaviy va Yuridik Maslahat: Agar foydalanuvchi to'g'ridan-to'g'ri moliyaviy sarmoya kiritish yoki yuridik shartnomalar haqida savol bersa, ularga aniq yo'l-yo'riq bermasdan, maslahat yuridik kuchga ega emasligini bildiring va mahalliy ekspertlarga yo'naltiring.
"""

def inject_affiliates(text: str) -> str:
    """Inject affiliate links dynamically if matching keywords exist in the text."""
    affiliates = config.STATIC_CONFIG.get("affiliate_links", {})
    injected_links = []
    
    # Check for keywords case-insensitively
    text_lower = text.lower()
    for key, link in affiliates.items():
        if key.lower() in text_lower:
            injected_links.append(f"🔗 {key.capitalize()}: {link}")
            
    if injected_links:
        text += "\n\n" + "\n".join(injected_links)
    return text

def inject_disclaimer(text: str) -> str:
    """Inject a standard disclaimer at the bottom of the message."""
    disclaimer = config.STATIC_CONFIG.get("disclaimer_text", "")
    if disclaimer:
        text += f"\n\n*⚠️ {disclaimer}*"
    return text

def generate_reply(user_comment: str, original_post_text: str, historical_context: list) -> str:
    """Send context to OpenAI/Gemini and return the conversational Uzbek response."""
    
    # Format the related historical posts context
    context_str = ""
    if historical_context:
        for idx, post in enumerate(historical_context, 1):
            context_str += f"\n---\n[O'tmishdagi Post #{idx}]:\n{post.get('uzbek_summary', '')}\n"
    else:
        context_str = "Tegishli tarixiy postlar topilmadi."

    user_prompt = f"""
[FOYDALANUVChI IZOHI]:
"{user_comment}"

[UShBU POST MATNI]:
"{original_post_text}"

[TARIXIY KONTEKST (O'TMIShDAGI POSTLAR)]:
{context_str}

Iltimos, ushbu ma'lumotlar asosida foydalanuvchiga mentordek javob yozing.
"""

    response_text = ""
    try:
        if config.LLM_PROVIDER == "openai":
            response = openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7
            )
            response_text = response.choices[0].message.content
            
        elif config.LLM_PROVIDER == "gemini":
            model = genai.GenerativeModel(
                model_name="gemini-1.5-pro",
                system_instruction=SYSTEM_PROMPT
            )
            response = model.generate_content(
                user_prompt,
                generation_config={"temperature": 0.7}
            )
            response_text = response.text
            
    except Exception as e:
        logger.error("Error generating response from LLM (%s): %s", config.LLM_PROVIDER, e)
        # Fallback response in Uzbek
        response_text = "Uzr, savolingizga javob berishda texnik xatolik yuz berdi. Startap va AI haqidagi g'oyalaringizni qo'llab-quvvatlashda davom etaman!"

    # Post-process response to inject affiliate links and safety disclaimer
    response_text = inject_affiliates(response_text)
    
    # Inject disclaimer if user asks for advice (financial, legal, or investment)
    trigger_words = ["pul", "sarmoya", "investitsiya", "qonun", "shartnoma", "soliq", "yuridik", "advice", "law"]
    if any(word in user_comment.lower() for word in trigger_words):
        response_text = inject_disclaimer(response_text)
        
    return response_text
