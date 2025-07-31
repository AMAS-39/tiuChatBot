from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import json
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import os
import re
from numpy.linalg import norm
from difflib import get_close_matches
# Load the model
model = SentenceTransformer("all-mpnet-base-v2")



# Load Handbook Embeddings
with open("final_handbook_embeddings.json", "r", encoding="utf-8") as f:
    handbook_data = json.load(f)
handbook_texts = [item["text"] for item in handbook_data]
handbook_embeddings = np.array([item["embedding"] for item in handbook_data])
handbook_index = faiss.IndexFlatL2(handbook_embeddings.shape[1])
handbook_index.add(handbook_embeddings)

# Load Department Embeddings
with open("final_department_embeddings.json", "r", encoding="utf-8") as f:
    dept_data = json.load(f)
dept_texts = [item["text"] for item in dept_data]
dept_embeddings = np.array([item["embedding"] for item in dept_data])
dept_index = faiss.IndexFlatL2(dept_embeddings.shape[1])
dept_index.add(dept_embeddings)

# Setup FastAPI
app = FastAPI()
known_departments = [d.get("department", "").strip().lower() for d in dept_data]
print("Departments in data:", known_departments)


personality_examples = {
    "I like designing systems and solving problems": "Computer Engineering",
    "I enjoy teaching and technology": "Computer Education",
    "I love biology and want to teach": "Biology Education",
    "I want to become a diplomat": "International Relations",
    "I like organizing events and people": "Business Administration"
}
# Personality Matching Setup
personality_keys = list(personality_examples.keys())
personality_values = list(personality_examples.values())
personality_embeddings = model.encode(personality_keys)
personality_index = faiss.IndexFlatL2(len(personality_embeddings[0]))
personality_index.add(np.array(personality_embeddings))

def match_personality_department(user_msg):
    emb = model.encode([user_msg])
    D, I = personality_index.search(emb, 1)
    return personality_values[I[0][0]]


# Category classifier
# Category classifier
category_examples = {
    "career": [
        "What jobs can I get after this department?",
        "What are the future opportunities for graduates?",
        "What can I become after studying Computer Education?",
        "What career paths are available?",
        "What is the job market like for graduates?",
        "What companies hire from this department?",
        "What is the average salary after graduation?",
        "What are the employment prospects?",
        "Which industries can I work in?",
        "What professional roles can I pursue?"
    ],
    "course": [
        "What courses will I study?",
        "What subjects are taught in this program?",
        "What is the curriculum like?",
        "What topics are covered in the courses?",
        "What are the main subjects?",
        "What will I learn in this department?",
        "What modules are included?",
        "What is the course structure?",
        "What are the core subjects?",
        "What academic content is covered?"
    ],
    "internship": [
        "Where do students do internships?",
        "What internship opportunities are available?",
        "How long is the internship period?",
        "Is internship mandatory?",
        "What companies offer internships?",
        "When do students start internships?",
        "What do students do during internships?",
        "How are internships arranged?",
        "What are the internship requirements?",
        "Can I choose my internship location?"
    ],
    "requirements": [
        "What are the admission requirements?",
        "What grades do I need to get in?",
        "What are the entry criteria?",
        "Do I need specific qualifications?",
        "What documents are required for application?",
        "Is there an entrance exam?",
        "What is the minimum GPA required?",
        "Are there any prerequisite courses?",
        "What are the language requirements?",
        "How competitive is the admission process?"
    ],
    "graduation": [
        "Do I have to do a graduation project?",
        "What are the graduation requirements?",
        "Is there a thesis requirement?",
        "What do I need to graduate?",
        "How long does it take to graduate?",
        "What is the final project about?",
        "Do I need to defend my thesis?",
        "What are the graduation criteria?",
        "Is there a capstone project?",
        "What is required for degree completion?"
    ],
    "electives": [
        "Can I take elective courses?",
        "What elective options are available?",
        "How many electives can I choose?",
        "Are there optional courses?",
        "Can I customize my curriculum?",
        "What additional courses can I take?",
        "Are there specialization tracks?",
        "Can I take courses from other departments?",
        "What are the elective requirements?",
        "How do I choose my electives?"
    ],
    "general": [
        "Tell me about this department.",
        "What is this program about?",
        "Give me an overview of this department.",
        "What should I know about this major?",
        "Can you describe this program?",
        "What is this department known for?",
        "What makes this program special?",
        "Tell me the basics about this major.",
        "What is the department's focus?",
        "Give me general information about this program."
    ],
    "degree": [
        "What is the major for this program?",
        "What degree will I receive?",
        "What type of degree is this?",
        "What is the degree title?",
        "What qualification will I get?",
        "What is the name of this degree?",
        "What major does this program offer?",
        "What certificate will I earn?",
        "What is the program title?",
        "What academic degree is awarded?"
    ]
}
category_labels = [k.split()[0] for k in category_examples.keys()]  # 'career 2' → 'career'
category_texts = list(category_examples.values())
category_embeddings = model.encode(category_texts)
category_index = faiss.IndexFlatL2(len(category_embeddings[0]))
category_index.add(np.array(category_embeddings))

def classify_question_semantic(text: str) -> str:
    text = text.lower()

    # 🔍 Rule-based keywords (fallback)
    if re.search(r"\b(job|career|future|opportunity|become|profession|work|hire|employment)\b", text):
        return "career"
    if re.search(r"\b(course|subject|learn|module|curriculum|topics|study)\b", text):
        return "course"
    if re.search(r"\b(internship|intern|training|mandatory internship)\b", text):
        return "internship"
    if re.search(r"\b(requirement|admission|grade|gpa|entry|exam|criteria|document)\b", text):
        return "requirements"
    if re.search(r"\b(graduation|thesis|project|final year|defend|capstone)\b", text):
        return "graduation"
    if re.search(r"\b(elective|optional|specialization|track|choose course)\b", text):
        return "electives"
    if re.search(r"\b(degree|certificate|qualification|title|major)\b", text):
        return "degree"
    if re.search(r"\b(compare|difference|vs)\b", text):
        return "comparison"
    if re.search(r"\b(recommend|suitable|match|best for me|interest|personality)\b", text):
        return "personality"

    # 👇 Use embedding fallback if rules didn't match
    emb = model.encode([text])
    D, I = category_index.search(emb, 1)
    return category_labels[I[0][0]]


class Question(BaseModel):
    message: str

def contains_exact_word(text, word_list):
    words = re.findall(r'\b\w+\b', text.lower())  # exact word tokens
    return any(word.lower() in words for word in word_list)

def extract_department_by_name(user_msg):
    msg = user_msg.lower()
    known_map = {dept.lower(): dept for dept in known_departments}  # original casing

    # Try full exact match first
    for dept in known_map:
        if dept in msg:
            return known_map[dept]

    # Try word-by-word match
    for word in msg.split():
        match = get_close_matches(word, known_map.keys(), n=1, cutoff=0.90)
        if match:
            return known_map[match[0]]

    # Try whole-sentence embedding similarity
    emb = model.encode([user_msg])
    D, I = dept_index.search(emb, 1)
    if I[0][0] != -1:
        return known_map[known_departments[I[0][0]]]

    return None



category_examples.update({
    "recommendation": "Which department is best for someone who likes technology and creativity?",
    "personality": "I’m good at drawing and communication",
    "interest_match": "I like hardware and software both"
})

category_labels = [k.split()[0] for k in category_examples.keys()]
category_texts = list(category_examples.values())
category_embeddings = model.encode(category_texts)
category_index = faiss.IndexFlatL2(len(category_embeddings[0]))
category_index.add(np.array(category_embeddings))


def extract_departments_comparison(user_msg):
    match = re.search(r"(?:difference between|compare|vs)\s+([a-zA-Z\s]+)\s+(?:and|vs)\s+([a-zA-Z\s]+)", user_msg)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return None, None

def synthesize_answer(entry, user_msg, user_emb):
    text = entry["text"]
    qtype = classify_question_semantic(user_msg)
    
    # Extra fallback logic to treat some fuzzy questions as career-related
    if qtype == "general":
       if re.search(r"\b(graduate|graduated|finish|complete).*(become|job|work|do|major|profession|future|career)\b", user_msg):
        qtype = "career"

    if text.strip().startswith("{"):
        try:
            data = json.loads(text)
            dept = data.get("department", "This department")
            if qtype == "internship":
                return f"{dept} offers internships like: {data.get('internship_info', 'N/A')}."
            elif qtype == "career":
                career = data.get('future_opportunities')
                if career:
                    return f"After graduating from {dept}, you could become: {career}."
                else:
                    # Try to fall back to description
                    desc = data.get('description', '').lower()
                    return f"{dept} graduates typically work in roles related to {desc[:100]}..."
            elif qtype == "course":
                courses = data.get("core_courses", [])
                return f"In {dept}, you'll study courses like: {', '.join(courses[:3])}..." if courses else f"{dept} offers a range of relevant courses."
            elif qtype == "requirements":
                return f"{dept} requires: {data.get('requirements', 'specific qualifications')}."
            elif qtype == "graduation":
                return f"{dept} might require a graduation project depending on the program."
            elif qtype == "electives":
                return f"{dept} may offer electives such as: {data.get('elective_courses', 'various optional subjects')}"
            elif qtype == "degree":
                degree = data.get('degree_name')
                if degree:
                    return f"{dept} leads to a degree in {degree}."
                else:
                    return f"Sorry, I couldn’t find the specific degree name for {dept}."

            else:
                desc = data.get("description", "").lower()
                ideal = data.get("ideal_student", "").lower()
                return f"{dept} trains students to {desc}. Ideal if you {ideal}."
        except Exception as e:
            return f"Couldn’t parse department info: {str(e)}"

    # Otherwise, raw handbook entry – rerank with cosine similarity + keyword overlap
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    sentences = [s for s in sentences if len(s.strip()) > 30 and not s.strip().startswith("-")]
    question_keywords = set(re.findall(r'\w+', user_msg.lower()))
    scored = []
    for s in sentences:
        if len(s.strip()) > 20:
            s_emb = model.encode(s)
            score = np.dot(s_emb, user_emb) / (norm(s_emb) * norm(user_emb))
            sentence_keywords = set(re.findall(r'\w+', s.lower()))
            boost = 0.02 * len(question_keywords & sentence_keywords)
            scored.append((s, score + boost))

    if scored:
        best_sentence, best_score = max(scored, key=lambda x: x[1])
        index = sentences.index(best_sentence)
        context = sentences[max(0, index - 1): index + 2]
        prefix = "This might help: " if best_score < 0.6 else "From the university handbook: "
        return f"{prefix}{' '.join(context)}"
    elif sentences:
        return f"From the university handbook: {sentences[0]}"
    else:
        return "Sorry, I couldn't extract a clear answer from the handbook entry."

def get_similar_answers(index, texts, user_emb, top_k=5, similarity_threshold=0.35):
    D, I = index.search(np.array([user_emb]), k=top_k)
    results = []
    for dist, idx in zip(D[0], I[0]):
        if idx == -1:
            continue
        similarity = 1 / (1 + dist)
        if similarity >= similarity_threshold:
            results.append({"text": texts[idx], "similarity": round(similarity, 3)})
    return sorted(results, key=lambda x: x["similarity"], reverse=True)

@app.post("/ask")
def ask_question(q: Question):
    user_msg = q.message.strip().lower()
    user_emb = model.encode(user_msg)

    greetings = ["hello", "hi", "hey", "how are you", "what's up", "good morning", "good afternoon", "good evening"]
    gratitude = ["thank you", "thanks", "appreciate it", "grateful", "thx"]

    if contains_exact_word(user_msg, greetings):
        return {"source": "chat", "answers": ["Hi there! 😊 How can I help you choose your department or answer university questions?"]}
    if contains_exact_word(user_msg, gratitude):
        return {"source": "chat", "answers": ["You're welcome! Let me know if you need anything else. 👋"]}

    # Prepare early
    detected_dept_name = None
    for dept in known_departments:
        if dept and dept in user_msg:
            detected_dept_name = dept
            break

# If not matched, fall back to the smart extractor
    if not detected_dept_name:
        detected_dept_name = extract_department_by_name(user_msg)

    dept1, dept2 = extract_departments_comparison(user_msg)

    # Personality-based fallback
    # Only use personality fallback if no department match and no course/career intent
    if not detected_dept_name and not dept1 and classify_question_semantic(user_msg) == "personality":
        guessed_dept = match_personality_department(user_msg)
        if guessed_dept:
            dept_emb = model.encode(guessed_dept)
            dept_match = get_similar_answers(dept_index, dept_texts, dept_emb, top_k=1)
            if dept_match:
                synthesized = synthesize_answer(dept_match[0], user_msg, user_emb)
                return {
                "source": "personality_match",
                "answers": [f"Based on your interests, you might enjoy **{guessed_dept}**.\n\n{synthesized}"]
            }
    dept1, dept2 = extract_departments_comparison(user_msg)
    if dept1 and dept2:
        emb1 = model.encode(dept1)
        emb2 = model.encode(dept2)
        sim1 = get_similar_answers(dept_index, dept_texts, emb1, top_k=1)
        sim2 = get_similar_answers(dept_index, dept_texts, emb2, top_k=1)

        if sim1 and sim2:
            ans1 = synthesize_answer(sim1[0], dept1, emb1)
            ans2 = synthesize_answer(sim2[0], dept2, emb2)
            return {
                "source": "department_comparison",
                "answers": ["\n\n".join([
                    f"**{dept1.title()}**: {ans1}",
                    f"**{dept2.title()}**: {ans2}"
                ])]
            }


    dept_results = get_similar_answers(dept_index, dept_texts, user_emb, top_k=10, similarity_threshold=0.4)
    handbook_results = get_similar_answers(handbook_index, handbook_texts, user_emb, top_k=5, similarity_threshold=0.4)

    best_dept_score = dept_results[0]["similarity"] if dept_results else 0
    best_handbook_score = handbook_results[0]["similarity"] if handbook_results else 0

    top_result = None
    source = "none"

    if best_dept_score >= best_handbook_score and dept_results:
        top_result = dept_results[0]
        source = "department"
    elif handbook_results:
        top_result = handbook_results[0]
        source = "handbook"

    if top_result:
        synthesized = synthesize_answer(top_result, user_msg, user_emb)
        return {"source": source, "answers": [synthesized]}
    else:
        return {"source": "none", "answers": ["Sorry, I couldn't find a good match. Try rephrasing."]}

# Serve UI
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
def get_chat_ui():
    with open(os.path.join("static", "chat.html"), "r", encoding="utf-8") as f:
        return f.read()
