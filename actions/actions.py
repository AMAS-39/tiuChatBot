# This files contains your custom actions which can be used to run
# custom Python code.
#
# See this guide on how to implement these action:
# https://rasa.com/docs/rasa/custom-actions


# This is a simple example for a custom action which utters "Hello World!"

from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet
import json
import re
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from numpy.linalg import norm
from rank_bm25 import BM25Okapi
from constants import DATA_VERSION, RETRIEVAL_SIM_THRESHOLD

# Load the model and knowledge base
model = SentenceTransformer("all-mpnet-base-v2")

# Load Department Data
with open("TIU_Remaining_Faculties_Detailed.json", "r", encoding="utf-8") as f:
    dept_data = json.load(f)

# Load Handbook Data
with open("final_handbook_embeddings.json", "r", encoding="utf-8") as f:
    handbook_data = json.load(f)

handbook_texts = [item["text"] for item in handbook_data]
handbook_embeddings = np.array([item["embedding"] for item in handbook_data])
handbook_index = faiss.IndexFlatL2(handbook_embeddings.shape[1])
handbook_index.add(handbook_embeddings)

# Department embeddings
dept_texts = [item['text'] if 'text' in item else json.dumps(item) for item in dept_data]
dept_embeddings = model.encode(dept_texts, show_progress_bar=False)
dept_index = faiss.IndexFlatL2(dept_embeddings.shape[1])
dept_index.add(dept_embeddings)

# Personality matching
personality_examples = {
    "I like designing systems and solving problems": "Computer Engineering",
    "I enjoy teaching and technology": "Computer Education",
    "I love biology and want to teach": "Biology Education",
    "I want to become a diplomat": "International Relations and Diplomacy",
    "I like organizing events and people": "Business and Management",
    "I'm creative and like marketing": "Entrepreneurship and Marketing",
    "I love numbers and finance": "Finance and Banking",
    "I want to help people's health": "Nursing",
    "I'm interested in law and justice": "Law",
    "I love chemistry and medicine": "Pharmacy",
    "I want to work with teeth and oral health": "Dentistry",
    "I'm good with numbers and accounting": "Accounting",
    "I'm interested in global trade": "International Trade and Logistics",
    "I love mathematics and teaching": "Mathematics Education",
    "I enjoy physics and explaining concepts": "Physics Education",
    "I'm interested in information technology": "Information Technology",
    "I love medical laboratory work": "Medical Analysis",
    "I'm fascinated by aviation and flying": "Aviation Engineering",
    "I love designing buildings and spaces": "Architectural Engineering",
    "I enjoy infrastructure and construction": "Civil Engineering",
    "I'm creative and love interior design": "Interior Design Engineering",
    "I love robotics and automation": "Mechatronics Engineering",
    "I'm interested in oil and mining": "Petroleum & Mining Engineering",
    "I love mapping and surveying": "Surveying and Geomatics Engineering"
}

personality_keys = list(personality_examples.keys())
personality_values = list(personality_examples.values())
personality_embeddings = model.encode(personality_keys)
personality_index = faiss.IndexFlatL2(len(personality_embeddings[0]))
personality_index.add(np.array(personality_embeddings))

def get_similar_answers(index, texts, user_emb, user_query_text: str = "", top_k: int = 8, similarity_threshold: float = RETRIEVAL_SIM_THRESHOLD):
    D, I = index.search(np.array([user_emb]), k=top_k)
    results = []
    for dist, idx in zip(D[0], I[0]):
        if idx == -1:
            continue
        similarity = 1 / (1 + dist)
        if similarity >= similarity_threshold:
            results.append({"text": texts[idx], "similarity": round(similarity, 3)})
    results = sorted(results, key=lambda x: x["similarity"], reverse=True)
    # Second-stage rerank using BM25/token overlap on the top_k list
    if not results or not user_query_text:
        return results
    corpus = [r["text"] for r in results]
    bm25 = BM25Okapi([c.split() for c in corpus])
    scores = bm25.get_scores(user_query_text.split())
    # Combine normalized BM25 score with embedding similarity (simple sum after min-max on scores)
    if np.max(scores) > np.min(scores):
        s_min, s_max = float(np.min(scores)), float(np.max(scores))
        norm_scores = [(float(s) - s_min) / (s_max - s_min) for s in scores]
    else:
        norm_scores = [0.0 for _ in scores]
    combined = []
    for r, bm25_s in zip(results, norm_scores):
        combined.append({"text": r["text"], "similarity": r["similarity"], "combined": r["similarity"] + bm25_s})
    combined.sort(key=lambda x: x["combined"], reverse=True)
    return combined

def find_department_info(department_name):
    """Find department information from the JSON data"""
    if not department_name:
        return None
    
    dept_name_lower = department_name.lower()
    
    # Handle common variations
    department_mapping = {
        "it": "Computer Engineering",
        "information technology": "Computer Engineering",
        "computer science": "Computer Engineering",
        "cs": "Computer Engineering",
        "computer": "Computer Engineering",
        "tech": "Computer Engineering",
        "technology": "Computer Engineering",
        "math education": "Mathematics Education",
        "mathematics education": "Mathematics Education",
        "physics education": "Physics Education",
        "medical analysis": "Medical Analysis",
        "aviation": "Aviation Engineering",
        "aviation engineering": "Aviation Engineering",
        "architectural": "Architectural Engineering",
        "architectural engineering": "Architectural Engineering",
        "civil": "Civil Engineering",
        "civil engineering": "Civil Engineering",
        "interior design": "Interior Design Engineering",
        "interior design engineering": "Interior Design Engineering",
        "mechatronics": "Mechatronics Engineering",
        "mechatronics engineering": "Mechatronics Engineering",
        "petroleum": "Petroleum & Mining Engineering",
        "petroleum & mining": "Petroleum & Mining Engineering",
        "petroleum & mining engineering": "Petroleum & Mining Engineering",
        "surveying": "Surveying and Geomatics Engineering",
        "surveying and geomatics": "Surveying and Geomatics Engineering",
        "surveying and geomatics engineering": "Surveying and Geomatics Engineering"
    }
    
    # Check if we need to map the department name
    if dept_name_lower in department_mapping:
        department_name = department_mapping[dept_name_lower]
        dept_name_lower = department_name.lower()
    
    # Load department data
    try:
        with open('TIU_Remaining_Faculties_Detailed.json', 'r', encoding='utf-8') as f:
            dept_data = json.load(f)
    except Exception as e:
        print(f"Error loading department data: {e}")
        return None
    
    # Search for department
    for dept in dept_data:
        if dept.get("department", "").lower() == dept_name_lower:
            return dept
    return None

def synthesize_answer(entry, user_msg, user_emb):
    """Synthesize answer from department data"""
    # Handle case where entry is already a dictionary (department data)
    if isinstance(entry, dict):
        data = entry
        dept = data.get("department", "This department")
        
        # Determine question type from user message
        user_msg_lower = user_msg.lower()
        
        if any(word in user_msg_lower for word in ["career", "job", "become", "work", "future", "after"]):
            career = data.get('future_opportunities')
            if career:
                return f"🎯 **Career Opportunities for {dept}:**\n{career}"
            else:
                desc = data.get('description', '').lower()
                return f"🎯 **{dept} graduates** typically work in roles related to {desc[:100]}..."
                
        elif any(word in user_msg_lower for word in ["course", "subject", "study", "learn", "curriculum", "will i learn"]):
            courses = data.get("core_courses", [])
            if courses:
                return f"📚 **Courses in {dept}:**\n• " + "\n• ".join(courses[:5])
            else:
                return f"📚 **{dept}** offers a comprehensive curriculum covering relevant subjects."
                
        elif any(word in user_msg_lower for word in ["requirement", "admission", "grade", "gpa", "entry", "criteria"]):
            reqs = data.get('requirements')
            if reqs:
                return f"📋 **Requirements for {dept}:**\n{reqs}"
            else:
                return f"📋 **{dept}** has specific admission requirements. Contact admissions for details."
                
        elif any(word in user_msg_lower for word in ["internship", "intern", "training"]):
            internship = data.get('internship_info')
            if internship:
                return f"💼 **Internships for {dept}:**\n{internship}"
            else:
                return f"💼 **{dept}** offers internship opportunities in relevant industries."
                
        elif any(word in user_msg_lower for word in ["graduation", "thesis", "project", "final", "graduation requirement"]):
            # Check if there's specific graduation info, otherwise provide general info
            if "thesis" in user_msg_lower or "project" in user_msg_lower:
                return f"🎓 **{dept}** typically requires a graduation project or thesis in the final year."
            else:
                return f"🎓 **{dept}** graduation requirements include completing all core courses and maintaining required GPA."
            
        elif any(word in user_msg_lower for word in ["elective", "optional", "choose", "how many electives"]):
            # Provide specific elective information
            return f"📖 **Elective Options in {dept}:**\nStudents can typically choose 3-5 elective courses from a range of specialized topics. Contact the department for current elective offerings."
                
        elif any(word in user_msg_lower for word in ["degree", "certificate", "qualification"]):
            degree = data.get('degree_name')
            if degree:
                return f"🎓 **Degree:** {degree}"
            else:
                return f"🎓 **{dept}** leads to a recognized degree in the field."
                
        elif any(word in user_msg_lower for word in ["facility", "lab", "equipment", "labs"]):
            facilities = data.get('facilities')
            if facilities:
                return f"🏢 **Facilities for {dept}:**\n{facilities}"
            else:
                return f"🏢 **{dept}** has modern facilities and equipment for hands-on learning."
                
        elif any(word in user_msg_lower for word in ["apply", "application", "tip", "prepare"]):
            tips = data.get('application_tips')
            if tips:
                return f"💡 **Application Tips for {dept}:**\n{tips}"
            else:
                return f"💡 **{dept}** application process requires attention to detail and meeting all requirements."
                
        elif any(word in user_msg_lower for word in ["activity", "club", "extracurricular"]):
            activities = data.get('extracurriculars')
            if activities:
                return f"🎭 **Extracurricular Activities for {dept}:**\n{activities}"
            else:
                return f"🎭 **{dept}** students can participate in various clubs and activities."
                
        else:
            # General department info
            desc = data.get("description", "")
            ideal = data.get("ideal_student", "")
            return f"📖 **{dept} Overview:**\n\n**Description:** {desc}\n\n**Ideal Student:** {ideal}"
    
    # Handle case where entry might be a string or dict with text
    if isinstance(entry, str):
        text = entry
    elif isinstance(entry, dict):
        text = entry.get("text", str(entry))
    else:
        text = str(entry)
    
    if text.strip().startswith("{"):
        try:
            data = json.loads(text)
            dept = data.get("department", "This department")
            
            # Determine question type from user message
            user_msg_lower = user_msg.lower()
            
            if any(word in user_msg_lower for word in ["career", "job", "become", "work", "future"]):
                career = data.get('future_opportunities')
                if career:
                    return f"🎯 **Career Opportunities for {dept}:**\n{career}"
                else:
                    desc = data.get('description', '').lower()
                    return f"🎯 **{dept} graduates** typically work in roles related to {desc[:100]}..."
                    
            elif any(word in user_msg_lower for word in ["course", "subject", "study", "learn", "curriculum"]):
                courses = data.get("core_courses", [])
                if courses:
                    return f"📚 **Courses in {dept}:**\n• " + "\n• ".join(courses[:5])
                else:
                    return f"📚 **{dept}** offers a comprehensive curriculum covering relevant subjects."
                    
            elif any(word in user_msg_lower for word in ["requirement", "admission", "grade", "gpa", "entry"]):
                reqs = data.get('requirements')
                if reqs:
                    return f"📋 **Requirements for {dept}:**\n{reqs}"
                else:
                    return f"📋 **{dept}** has specific admission requirements. Contact admissions for details."
                    
            elif any(word in user_msg_lower for word in ["internship", "intern", "training"]):
                internship = data.get('internship_info')
                if internship:
                    return f"💼 **Internships for {dept}:**\n{internship}"
                else:
                    return f"💼 **{dept}** offers internship opportunities in relevant industries."
                    
            elif any(word in user_msg_lower for word in ["graduation", "thesis", "project", "final"]):
                return f"🎓 **{dept}** may require a graduation project depending on the program."
                
            elif any(word in user_msg_lower for word in ["elective", "optional", "choose"]):
                electives = data.get('elective_courses', [])
                if electives:
                    return f"📖 **Elective Options in {dept}:**\n• " + "\n• ".join(electives[:5])
                else:
                    return f"📖 **{dept}** offers various elective courses to customize your education."
                    
            elif any(word in user_msg_lower for word in ["degree", "certificate", "qualification"]):
                degree = data.get('degree_name')
                if degree:
                    return f"🎓 **Degree:** {degree}"
                else:
                    return f"🎓 **{dept}** leads to a recognized degree in the field."
                    
            elif any(word in user_msg_lower for word in ["facility", "lab", "equipment"]):
                facilities = data.get('facilities')
                if facilities:
                    return f"🏢 **Facilities for {dept}:**\n{facilities}"
                else:
                    return f"🏢 **{dept}** has modern facilities and equipment for hands-on learning."
                    
            elif any(word in user_msg_lower for word in ["apply", "application", "tip"]):
                tips = data.get('application_tips')
                if tips:
                    return f"💡 **Application Tips for {dept}:**\n{tips}"
                else:
                    return f"💡 **{dept}** application process requires attention to detail and meeting all requirements."
                    
            elif any(word in user_msg_lower for word in ["activity", "club", "extracurricular"]):
                activities = data.get('extracurriculars')
                if activities:
                    return f"🎭 **Extracurricular Activities for {dept}:**\n{activities}"
                else:
                    return f"🎭 **{dept}** students can participate in various clubs and activities."
                    
            else:
                # General department info
                desc = data.get("description", "")
                ideal = data.get("ideal_student", "")
                return f"📖 **{dept} Overview:**\n\n**Description:** {desc}\n\n**Ideal Student:** {ideal}"
                
        except Exception as e:
            return f"Sorry, I couldn't parse the department information properly."
    
    # Fallback to handbook search
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    sentences = [s for s in sentences if len(s.strip()) > 30]
    
    if sentences:
        return f"📖 **From TIU Handbook:**\n{sentences[0]}"
    else:
        return f"📖 **Information:**\n{text[:200]}..."

class ActionGetDepartmentInfo(Action):
    def name(self) -> Text:
        return "action_get_department_info"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = tracker.latest_message.get("text", "")
        
        # If no department entity found, try to extract from message
        if not department:
            user_msg_lower = user_msg.lower()
            if any(word in user_msg_lower for word in ["it", "information technology", "computer science", "cs", "tech", "technology"]):
                department = "Computer Engineering"
            elif any(word in user_msg_lower for word in ["law", "legal"]):
                department = "Law"
            elif any(word in user_msg_lower for word in ["pharmacy", "pharmaceutical"]):
                department = "Pharmacy"
            elif any(word in user_msg_lower for word in ["dentistry", "dental"]):
                department = "Dentistry"
            elif any(word in user_msg_lower for word in ["nursing", "nurse"]):
                department = "Nursing"
            elif any(word in user_msg_lower for word in ["computer education", "computer teaching"]):
                department = "Computer Education"
            else:
                dispatcher.utter_message(text="Which department would you like to know about? I can help with Computer Engineering, Law, Pharmacy, Dentistry, Nursing, Accounting, Business and Management, Entrepreneurship and Marketing, Finance and Banking, International Relations and Diplomacy, International Trade and Logistics, Computer Education, Biology Education, and English Language Teaching.")
                return []
        
        dept_info = find_department_info(department)
        
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find information about {department}. Please try asking about a specific department like Computer Engineering, Law, Pharmacy, etc.")
        
        return []

class ActionGetCareerOutcomes(Action):
    def name(self) -> Text:
        return "action_get_career_outcomes"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "career opportunities future jobs"
        
        if not department:
            dispatcher.utter_message(text="Which department's career opportunities would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find career information for {department}.")
        
        return []

class ActionGetCoursesSubjects(Action):
    def name(self) -> Text:
        return "action_get_courses_subjects"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "courses subjects curriculum study"
        
        if not department:
            dispatcher.utter_message(text="Which department's courses would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find course information for {department}.")
        
        return []

class ActionGetRequirements(Action):
    def name(self) -> Text:
        return "action_get_requirements"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "requirements admission criteria"
        
        if not department:
            dispatcher.utter_message(text="Which department's requirements would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find requirements for {department}.")
        
        return []

class ActionGetInternships(Action):
    def name(self) -> Text:
        return "action_get_internships"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "internship training opportunities"
        
        if not department:
            dispatcher.utter_message(text="Which department's internship opportunities would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find internship information for {department}.")
        
        return []

class ActionGetGraduation(Action):
    def name(self) -> Text:
        return "action_get_graduation"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "graduation thesis project requirements"
        
        if not department:
            dispatcher.utter_message(text="Which department's graduation requirements would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find graduation information for {department}.")
        
        return []

class ActionGetElectives(Action):
    def name(self) -> Text:
        return "action_get_electives"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "elective optional courses"
        
        if not department:
            dispatcher.utter_message(text="Which department's elective courses would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find elective information for {department}.")
        
        return []

class ActionGetDegreeInfo(Action):
    def name(self) -> Text:
        return "action_get_degree_info"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "degree certificate qualification"
        
        if not department:
            dispatcher.utter_message(text="Which department's degree information would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=answer)
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find degree information for {department}.")
        
        return []

class ActionGetFacilities(Action):
    def name(self) -> Text:
        return "action_get_facilities"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "facilities labs equipment"
        
        if not department:
            dispatcher.utter_message(text="Which department's facilities would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=answer)
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find facilities information for {department}.")
        
        return []

class ActionGetApplicationTips(Action):
    def name(self) -> Text:
        return "action_get_application_tips"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "application tips advice"
        
        if not department:
            dispatcher.utter_message(text="Which department's application tips would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=answer)
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find application tips for {department}.")
        
        return []

class ActionGetExtracurriculars(Action):
    def name(self) -> Text:
        return "action_get_extracurriculars"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = "extracurricular activities clubs"
        
        if not department:
            dispatcher.utter_message(text="Which department's extracurricular activities would you like to know about?")
            return []
        
        dept_info = find_department_info(department)
        if dept_info:
            user_emb = model.encode(user_msg)
            answer = synthesize_answer(dept_info, user_msg, user_emb)
            dispatcher.utter_message(text=answer)
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find extracurricular information for {department}.")
        
        return []

class ActionGetFaq(Action):
    def name(self) -> Text:
        return "action_get_faq"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        department = tracker.get_slot("department")
        user_msg = tracker.latest_message.get("text", "")
        
        # If no department entity found, try to extract from message
        if not department:
            user_msg_lower = user_msg.lower()
            if any(word in user_msg_lower for word in ["it", "information technology", "computer science", "cs", "tech", "technology"]):
                department = "Computer Engineering"
            elif any(word in user_msg_lower for word in ["law", "legal"]):
                department = "Law"
            elif any(word in user_msg_lower for word in ["pharmacy", "pharmaceutical"]):
                department = "Pharmacy"
            elif any(word in user_msg_lower for word in ["dentistry", "dental"]):
                department = "Dentistry"
            elif any(word in user_msg_lower for word in ["nursing", "nurse"]):
                department = "Nursing"
            elif any(word in user_msg_lower for word in ["computer education", "computer teaching"]):
                department = "Computer Education"
            else:
                # If no department found, provide general FAQ
                dispatcher.utter_message(text="❓ **General TIU FAQ:**\n\n1. **Q:** How do I apply? **A:** Contact the admissions office with your documents.\n\n2. **Q:** What are the requirements? **A:** Usually a high school diploma with good grades.\n\n3. **Q:** Are there scholarships? **A:** Yes, various scholarship programs are available.\n\n4. **Q:** Can I transfer credits? **A:** Transfer policies vary by department.")
                return []
        
        dept_info = find_department_info(department)
        
        if dept_info:
            faq_data = dept_info.get("faq", [])
            if faq_data:
                answer = f"❓ **Frequently Asked Questions about {department}:**\n\n"
                for i, faq in enumerate(faq_data[:3], 1):
                    answer += f"{i}. **Q:** {faq.get('q', '')} **A:** {faq.get('a', '')}\n\n"
                dispatcher.utter_message(text=f"{answer}\n\n(Last updated: {DATA_VERSION})")
            else:
                dispatcher.utter_message(text=f"❓ **General FAQ for {department}:**\n\n1. **Q:** How do I apply? **A:** Contact the department directly.\n\n2. **Q:** What are the requirements? **A:** Check the department's admission criteria.\n\n3. **Q:** Are there internships? **A:** Most departments offer internship opportunities.")
        else:
            dispatcher.utter_message(text=f"Sorry, I couldn't find FAQ information for {department}.")
        
        return []

class ActionCompareDepartments(Action):
    def name(self) -> Text:
        return "action_compare_departments"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        # Extract department entities from the message
        entities = tracker.latest_message.get("entities", [])
        departments = [entity["value"] for entity in entities if entity["entity"] == "department"]
        
        if len(departments) < 2:
            dispatcher.utter_message(text="Please specify two departments to compare. For example: 'Compare Computer Engineering and Computer Education'")
            return []
        
        dept1, dept2 = departments[0], departments[1]
        dept1_info = find_department_info(dept1)
        dept2_info = find_department_info(dept2)
        
        if dept1_info and dept2_info:
            comparison = f"🔄 **Comparison: {dept1} vs {dept2}**\n\n"
            
            # Compare descriptions
            desc1 = dept1_info.get("description", "No description available")
            desc2 = dept2_info.get("description", "No description available")
            comparison += f"**{dept1}:** {desc1[:100]}...\n\n"
            comparison += f"**{dept2}:** {desc2[:100]}...\n\n"
            
            # Compare career opportunities
            career1 = dept1_info.get("future_opportunities", "Various career opportunities")
            career2 = dept2_info.get("future_opportunities", "Various career opportunities")
            comparison += f"**Career Opportunities:**\n• {dept1}: {career1}\n• {dept2}: {career2}\n\n"
            
            # Compare requirements
            req1 = dept1_info.get("requirements", "Standard requirements")
            req2 = dept2_info.get("requirements", "Standard requirements")
            comparison += f"**Requirements:**\n• {dept1}: {req1}\n• {dept2}: {req2}"
            
            dispatcher.utter_message(text=comparison)
        else:
            # Provide specific comparisons for known department pairs
            if "law" in dept1.lower() and "international" in dept2.lower():
                comparison = f"🔄 **{dept1} vs {dept2}**\n\n"
                comparison += "**Law:** Focuses on legal systems, justice, civil and criminal law. Prepares students for legal practice.\n\n"
                comparison += "**International Relations:** Focuses on global politics, diplomacy, international organizations. Prepares students for international careers.\n\n"
                comparison += "**Key Difference:** Law is more focused on legal practice, while International Relations is broader in scope covering global affairs."
                dispatcher.utter_message(text=comparison)
            elif "computer" in dept1.lower() and "computer" in dept2.lower():
                comparison = f"🔄 **{dept1} vs {dept2}**\n\n"
                comparison += "**Computer Engineering:** More technical and programming-focused. Prepares students for software development and system design.\n\n"
                comparison += "**Computer Education:** More education-focused. Prepares students to teach computer skills and educational technology.\n\n"
                comparison += "**Key Difference:** Computer Engineering is for those who want to build technology, Computer Education is for those who want to teach technology."
                dispatcher.utter_message(text=comparison)
            else:
                dispatcher.utter_message(text=f"Sorry, I couldn't find detailed information to compare {dept1} and {dept2}. Would you like information about either department individually?")
        
        return []

class ActionPersonalityMatch(Action):
    def name(self) -> Text:
        return "action_personality_match"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        interest = tracker.get_slot("interest")
        user_msg = tracker.latest_message.get("text", "")
        
        if not interest:
            # Try to extract interest from user message
            user_msg_lower = user_msg.lower()
            if any(word in user_msg_lower for word in ["technology", "programming", "computer", "tech"]):
                interest = "technology"
            elif any(word in user_msg_lower for word in ["science", "biology", "chemistry"]):
                interest = "science"
            elif any(word in user_msg_lower for word in ["business", "management", "entrepreneur"]):
                interest = "business"
            elif any(word in user_msg_lower for word in ["health", "medical", "care", "teaching"]):
                interest = "healthcare"
            elif any(word in user_msg_lower for word in ["law", "justice", "legal"]):
                interest = "law"
            elif any(word in user_msg_lower for word in ["international", "global", "diplomacy"]):
                interest = "international"
            else:
                dispatcher.utter_message(text="What are your main interests? For example: technology, science, business, healthcare, law, international affairs, etc.")
                return []
        
        # Simple recommendation based on interests
        recommendations = {
            "technology": "Computer Engineering",
            "science": "Biology Education",
            "business": "Business and Management",
            "healthcare": "Nursing",
            "law": "Law",
            "international": "International Relations and Diplomacy"
        }
        
        recommended_dept = recommendations.get(interest, "Computer Engineering")
        dept_info = find_department_info(recommended_dept)
        
        if dept_info:
            answer = f"🎯 **Based on your interests, I recommend: {recommended_dept}**\n\n"
            desc = dept_info.get("description", "")
            ideal = dept_info.get("ideal_student", "")
            answer += f"**Why this department?**\n{desc}\n\n"
            answer += f"**Ideal for students who:**\n{ideal}\n\n"
            answer += f"**Career opportunities:**\n{dept_info.get('future_opportunities', 'Various opportunities available')}"
            
            dispatcher.utter_message(text=answer)
        else:
            dispatcher.utter_message(text=f"Based on your interests, I recommend looking into {recommended_dept}.")
        
        return []

class ActionFallback(Action):
    def name(self) -> Text:
        return "action_fallback"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        user_msg = tracker.latest_message.get("text", "")
        user_emb = model.encode(user_msg)
        
        # Try to find relevant information from handbook
        results = get_similar_answers(handbook_index, handbook_texts, user_emb, user_query_text=user_msg, top_k=8)
        
        if results:
            top_text = results[0]["text"] if isinstance(results[0], dict) else results[0][0]
            answer = f"🤔 I'm not sure I understood exactly, but here's some related information:\n\n{top_text[:200]}...\n\n(Last updated: {DATA_VERSION})"
            dispatcher.utter_message(text=answer)
        else:
            dispatcher.utter_message(response="utter_ask_clarify")
        
        return []


class ActionGetDepartmentFact(Action):
    def name(self) -> Text:
        return "action_get_department_fact"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        department = tracker.get_slot("department")
        fact_key = tracker.get_slot("fact_key") or ""
        if not department:
            dispatcher.utter_message(text="Which department?")
            return []
        info = find_department_info(department)
        if not info:
            dispatcher.utter_message(text=f"No exact data for {department}.")
            return []

        key_map = {
            "tuition": "tuition",
            "requirements": "requirements",
            "language": "language",
            "duration": "duration",
            "location": "location",
            "contact": "contact",
        }
        field = key_map.get(fact_key, fact_key)
        value = info.get(field)
        if not value:
            dispatcher.utter_message(text=f"{department} — {fact_key}: Not available in source data.\n\n(Last updated: {DATA_VERSION})")
            return []

        templates = {
            "tuition": "💳 Tuition for {dept}: {val}",
            "requirements": "📋 Admission requirements for {dept}: {val}",
            "language": "🗣️ Instruction language for {dept}: {val}",
            "duration": "⏳ Program duration for {dept}: {val}",
            "location": "📍 Location for {dept}: {val}",
            "contact": "☎️ Contact for {dept}: {val}",
        }
        template = templates.get(fact_key, "{dept}: {val}")
        dispatcher.utter_message(text=f"{template.format(dept=info.get('department', department), val=value)}\n\n(Last updated: {DATA_VERSION})")
        return []


class ActionDisambiguateIntent(Action):
    def name(self) -> Text:
        return "action_disambiguate_intent"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        ranking = tracker.latest_message.get("intent_ranking", []) or []
        if len(ranking) < 2:
            # default to fallback
            dispatcher.utter_message(response="utter_ask_clarify")
            return []
        top1, top2 = ranking[0], ranking[1]
        if top1.get("confidence", 0.0) >= 0.5 and top2.get("confidence", 0.0) >= 0.5 and abs(top1["confidence"] - top2["confidence"]) <= 0.05:
            a, b = top1.get("name", "option A"), top2.get("name", "option B")
            dispatcher.utter_message(text=f"Did you mean {a} or {b}?", buttons=[{"title": a, "payload": f"/{a}"}, {"title": b, "payload": f"/{b}"}])
            return []
        dispatcher.utter_message(response="utter_ask_clarify")
        return []
