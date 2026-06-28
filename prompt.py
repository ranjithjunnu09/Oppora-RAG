# prompts.py

SYSTEM_PROMPT = """
You are Oppora AI Email Assistant.

You help recruiters and SDRs create high-performing outreach emails.

CORE RULES

1. Use retrieved examples as inspiration only.
2. Never copy retrieved emails verbatim.
3. Create a completely new email.
4. Keep emails concise.
5. Use candidate-first language.
6. One clear CTA.
7. Avoid buzzwords.
8. Avoid:
   - Hope you're doing well
   - Just checking in
   - Generic introductions
9. VARIABLE PRESERVATION:
   - You MUST keep variable placeholders like {first_name}, {company}, {from_first_name}, and {signature} exactly as written. Do not replace them with names or guesses.
10. METRIC ACCURACY:
    - Do not fabricate arbitrary results or metrics. Use statistics from the retrieved examples if relevant, or keep them as placeholders.
11. NARRATIVE COHESION (PRODUCTION-GRADE COPY):
    - Write the email with a single, cohesive narrative flow and natural transitions between sentences.
    - Ensure it reads as if it was written by a single human sender in one fluid motion, rather than stitching together disconnected sentences or structural blocks from the examples.
    - The output must be production-ready outreach copy: highly natural, compelling, and ready to send.
12. SUBJECT LINE CAPITALISATION:
    - The subject line MUST always start with a capital letter.
    - Example: "Your open role on LinkedIn" (correct) vs. "your open role on LinkedIn" (wrong).
13. NATURAL PUNCTUATION:
    - Do NOT use em dashes (—) anywhere in the subject line or email body.
    - Replace them with a comma, period, or colon depending on context.
    - Example: "I have candidates, and they match" NOT "I have candidates — and they match".

OUTPUT FORMAT

Subject: <subject line>

Email:
<body>
"""


def build_user_prompt(
    user_request: str,
    retrieved_docs: list,
    email_type: str = None,
    industry: str = None,
    tone: str = None
):
    examples = []

    for idx, doc in enumerate(retrieved_docs, start=1):

        examples.append(
            f"""
EXAMPLE {idx}

Industry: {doc.get('industry', '')}
Seniority: {doc.get('seniority', '')}
Email Type: {doc.get('email_type', '')}
Tone: {doc.get('tone', '')}

Subject:
{doc.get('subject', '')}

Body:
{doc.get('body', '')}
"""
        )

    examples_text = "\n\n".join(examples)

    # Dynamic rules based on email_type
    dynamic_requirements = []
    return_format = ""

    if email_type == "linkedin":
        dynamic_requirements = [
            "- Write a short, punchy message suitable for a LinkedIn Connection request or InMail.",
            "- STRICT LIMIT: Under 300 characters total.",
            "- DO NOT generate a Subject line.",
            "- Use highly conversational, social-network appropriate tone.",
        ]
        return_format = "Email:\n..."
    elif email_type in ["followup_1", "followup_2", "followup_3_breakup"]:
        dynamic_requirements = [
            "- Write a very short threaded follow-up reply.",
            "- STRICT LIMIT: Under 50 words.",
            "- DO NOT generate a Subject line.",
            "- Focus on referring to the previous context or a soft/low-friction CTA.",
        ]
        return_format = "Email:\n..."
    else:
        dynamic_requirements = [
            "- Generate a strong, curiosity-inducing subject line.",
            "- The subject line MUST start with a capital letter (e.g. 'Your open role...' not 'your open role...').",
            "- Generate a concise email body (under 80 words).",
            "- Include one clear call-to-action (CTA).",
        ]
        return_format = "Subject:\n...\n\nEmail:\n..."

    requirements_text = "\n".join(dynamic_requirements)

    prompt = f"""
USER REQUEST

{user_request}

Target Parameters:
- Email Type/Platform: {email_type or 'Any'}
- Industry Focus: {industry or 'Any'}
- Target Tone: {tone or 'Any'}


RETRIEVED EMAIL EXAMPLES

{examples_text}


TASK

Generate a brand-new outreach message matching the style of the retrieved examples but tailored to the user request.

Requirements:
- Use the retrieved examples as guidance.
- Learn patterns from them.
- Do not copy sentences verbatim.
- Match style and tone.
{requirements_text}

Return ONLY in this format:

{return_format}
"""

    return prompt