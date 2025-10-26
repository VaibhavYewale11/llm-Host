import os
import streamlit as st
from dotenv import load_dotenv
import json
import re
import pandas as pd
from io import BytesIO
from youtube_search import YoutubeSearch
from groq import Groq
from streamlit_tags import st_tags  
# Load environment variables
load_dotenv()
client = Groq(api_key=os.environ["GROQ_API_KEY"])
st.markdown("""
    <style>
    /* Make all inputs look consistent */
    .stTextInput > div > div > input,
    .stMultiSelect div[data-baseweb="select"] {
        border-radius: 8px !important;
        border: 1px solid #D9D2D4 !important;
        background-color: #262730 !important;
        color: white !important;
    }
    .stMultiSelect div[data-baseweb="select"] {
        min-height: 42px !important;
    }
    </style>
""", unsafe_allow_html=True)

# Function to safely extract JSON from AI response
def extract_json(text):
    try:
        return json.loads(text)
    except:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError("No valid JSON found in response")

# Function to convert DataFrame to Excel bytes
def to_excel(df):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Course Roadmap")
    return output.getvalue()

# Function to process button click
def generate_course(sub_input, time, inp1, inp2):
    if not sub_input or time <= 0:
        st.error("Please enter valid inputs.")
        return

    # Initialize progress bar
    progress = st.progress(0)
    progress_text = st.empty()
    
    # Step 1: Generate the course from Groq LLM
    progress_text.text("Generating course design...")

    prompt = f"""
    You are a great course designer.
    Now design a detailed and specific course to learn {sub_input} in {time} to {time + 2} hours.
    Considering I have knowledge in the field of {inp1} and {', '.join(inp2)} subjects.
    Include all topics from beginner level to advanced level. 

    Respond ONLY in valid JSON. Do not add explanations, notes, or markdown formatting.

    Example:
    {{
      "course_title": "",
      "description": "",
      "required_time": "",
      "modules": [
          {{
          "module_title": "",
          "elapsed_time": "",
          "topics": ["", "", ""]
          }}
      ],
      "prerequisites": ""
    }}
    """

    response = client.chat.completions.create(
        model="gemma2-9b-it",
        messages=[
            {"role": "system", "content": "You are a strict JSON generator. Respond ONLY with valid JSON."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=2048,
    )

    ai_text = response.choices[0].message.content.strip()
    progress.progress(33)
    
    # Parse response to JSON safely
    try:
        progress_text.text("Parsing AI response...")
        res = extract_json(ai_text)
    except Exception as e:
        st.error(f"Failed to parse the response: {e}\n\nRaw output:\n{ai_text}")
        return
    progress.progress(50)

    # Step 2: Add YouTube links for each module
    progress_text.text("Fetching resources...")
    for i, module in enumerate(res["modules"]):
        search_term = f"{module['module_title']} {', '.join(module['topics'])}"
        results = YoutubeSearch(search_term, max_results=10).to_dict()
        module['ytlink'] = f"https://youtu.be/{results[0]['id']}" if results else "No link available"
        progress.progress(50 + int(40 * (i + 1) / len(res["modules"])))

    # Step 3: Generate Markdown Table (Display only)
    progress_text.text("Generating markdown...")
    markdown = f"# {res['course_title']}\n\n"
    markdown += f"**Description:** {res['description']}\n\n"
    markdown += "## Prerequisites\n\n"
    markdown += f"{res['prerequisites']}\n\n"
    markdown += "## Modules\n\n"
    markdown += "| Module Titles | Elapsed time | Topics | YouTube Link |\n"
    markdown += "|---------------|--------------|--------|--------------|\n"

    for module in res["modules"]:
        topics = "<br>".join(module["topics"])
        ytlink = module.get("ytlink", "No link available")
        markdown += f"| {module['module_title']} | {module['elapsed_time']} | {topics} | [Watch here]({ytlink}) |\n"

    progress.progress(100)
    progress_text.text("Course generated!")

    # Show Markdown table
    st.markdown(markdown, unsafe_allow_html=True)

    # Step 4: Create DataFrame only for Excel download
    df = pd.DataFrame([
        {
            "Module Titles": module["module_title"],
            "Elapsed time": module["elapsed_time"],
            "Topics": ", ".join(module["topics"]),
            "YouTube Link": module.get("ytlink", "No link available")
        }
        for module in res["modules"]
    ])

    # Download button for Excel
    excel_data = to_excel(df)
    st.markdown("---")
    st.download_button(
        label="📥 Download Course Plan",
        data=excel_data,
        file_name="course_plan.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# Streamlit UI
st.title("Roadmap Generator 🤖")
st.write("Generate a detailed learning roadmap for any subject!")

inp1 = st.text_input("Enter the last course you were enrolled in:", placeholder="Enter education you have completed...")

# inp2_raw = st.text_input("Enter the subjects you have studied separated by ',' ", placeholder="Subject 1, Subject 2...")
# inp2 = [s.strip() for s in inp2_raw.split(",") if s.strip()]
inp2 = st_tags(
    label="Enter the subjects you have studied:",
    text="Press enter after typing each subject",
    value=[],  # initial values
    suggestions=["Math", "Physics", "AI", "NLP", "Python", "Java", "Statistics","Engineering Mathematics", "Engineering..."],  # optional suggestions
    maxtags=-1,  # unlimited
)
sub_input = st.text_input("Enter the subject name:", placeholder="E.g., Data Science, Web Development")
time = st.number_input("Enter the time in hours:", min_value=5, step=1)

if st.button("Generate"):
    generate_course(sub_input, int(time), inp1, inp2)

st.write(""" <hr> 
        <Style>
        body{
        color: white;
        box-sizing: border-box;
        }
        a{
        color: white;
        text-decoration: none;
        }
        hr{
        left:0;
        bottom:0;
        }
        </style>
        """, unsafe_allow_html=True)
st.write("""Created with ❤️ by <a href = "https://github.com/gpsworld">gpsworld</a>""", unsafe_allow_html=True)

# import os
# import streamlit as st
# from dotenv import load_dotenv
# import json
# import re
# from youtube_search import YoutubeSearch
# from groq import Groq

# # Load environment variables
# load_dotenv()
# client = Groq(api_key=os.environ["GROQ_API_KEY"])

# # -------------------------------
# # Utility: Fix and extract JSON
# # -------------------------------
# def extract_json(text):
#     try:
#         return json.loads(text)
#     except:
#         # Try regex extraction if AI added extra text
#         match = re.search(r"\{.*\}", text, re.DOTALL)
#         if match:
#             cleaned = match.group()

#             # Fix common formatting mistakes
#             cleaned = re.sub(r'(\d+(\.\d+)?)\s+hours', r'"\1 hours"', cleaned)  # Quote hours
#             cleaned = re.sub(r'(\d+)\s+hour', r'"\1 hour"', cleaned)            # Quote singular hour
#             cleaned = re.sub(r'"\s*(\d+)"', r'"\1"', cleaned)                   # Remove double quotes

#             return json.loads(cleaned)
#         raise ValueError("No valid JSON found in response")

# # -------------------------------
# # Main course generation function
# # -------------------------------
# def generate_course(sub_input, time, inp1, inp2):
#     if not sub_input or time <= 0:
#         st.error("Please enter valid inputs.")
#         return

#     # Initialize progress bar
#     progress = st.progress(0)
#     progress_text = st.empty()
    
#     # Step 1: Generate the course from Groq LLM
#     progress_text.text("Generating course design...")

#     prompt = f"""
#     You are a great course designer.
#     Now design a detailed and specific course to learn {sub_input} in {time} to {time + 2} hours.
#     Considering I have knowledge in the field of {inp1} and {', '.join(inp2)} subjects.
#     Include all topics from beginner level to advanced level. 

#     Respond ONLY in valid JSON. Do not add explanations, notes, or markdown formatting.

#     Example:
#     {{
#       "course_title": "",
#       "description": "",
#       "required_time": "",
#       "modules": [
#           {{
#           "module_title": "",
#           "elapsed_time": "",
#           "topics": ["", "", ""]
#           }}
#       ],
#       "prerequisites": ""
#     }}
#     """

#     try:
#         response = client.chat.completions.create(
#             model="gemma2-9b-it",
#             messages=[
#                 {"role": "system", "content": "You are a strict JSON generator. Respond ONLY with valid JSON."},
#                 {"role": "user", "content": prompt}
#             ],
#             temperature=0.7,
#             max_tokens=2048,
#         )
#         ai_text = response.choices[0].message.content.strip()
#     except Exception as e:
#         st.error(f"Groq API Error: {e}")
#         return

#     progress.progress(33)
    
#     # Step 2: Parse response to JSON safely
#     try:
#         progress_text.text("Parsing AI response...")
#         res = extract_json(ai_text)
#     except Exception as e:
#         with st.expander("Show Raw AI Output"):
#             st.text(ai_text)
#         st.error(f"Failed to parse the response: {e}")
#         return
#     progress.progress(50)

#     # Step 3: Add YouTube links for each module
#     progress_text.text("Fetching resources...")
#     for i, module in enumerate(res.get("modules", [])):
#         search_term = f"{module['module_title']} {', '.join(module['topics'])}"
#         try:
#             results = YoutubeSearch(search_term, max_results=5).to_dict()
#             if results and "id" in results[0]:
#                 module['ytlink'] = f"https://youtu.be/{results[0]['id']}"
#             else:
#                 module['ytlink'] = "No link available"
#         except Exception:
#             module['ytlink'] = "No link available"
#         progress.progress(50 + int(40 * (i + 1) / len(res["modules"])))

#     # Step 4: Generate Markdown
#     progress_text.text("Generating markdown...")
#     markdown = f"# {res['course_title']}\n\n"
#     markdown += f"**Description:** {res['description']}\n\n"
#     markdown += "## Prerequisites\n\n"
#     markdown += f"{res['prerequisites']}\n\n"
#     markdown += "## Modules\n\n"
#     markdown += "| Module Titles | Elapsed time | Topics | YouTube Link |\n"
#     markdown += "|---------------|--------------|--------|--------------|\n"

#     for module in res["modules"]:
#         topics = "<br>".join(module["topics"])
#         ytlink = module.get("ytlink", "No link available")
#         markdown += f"| {module['module_title']} | {module['elapsed_time']} | {topics} | [Watch here]({ytlink}) |\n"

#     progress.progress(100)
#     progress_text.text("Course generated!")
    
#     # Display Markdown
#     st.markdown(markdown, unsafe_allow_html=True)

# # -------------------------------
# # Streamlit UI
# # -------------------------------
# st.title("Roadmap Generator 🤖")
# st.write("Generate a detailed learning roadmap for any subject!")

# inp1 = st.text_input("Enter the last course you were enrolled in:", placeholder="Enter education you have completed...")

# inp2_raw = st.text_input("Enter the subjects you have studied separated by ',' ", placeholder="Subject 1, Subject 2...")
# inp2 = [s.strip() for s in inp2_raw.split(",") if s.strip()]

# sub_input = st.text_input("Enter the subject name:", placeholder="E.g., Data Science, Web Development")
# time = st.number_input("Enter the time in hours:", min_value=5, step=1)

# if st.button("Generate"):
#     generate_course(sub_input, int(time), inp1, inp2)

# # Footer
# st.write(""" <hr> 
#         <style>
#         body{
#         color: white;
#         box-sizing: border-box;
#         }
#         a{
#         color: white;
#         text-decoration: none;
#         }
#         hr{
#         left:0;
#         bottom:0;
#         }
#         </style>
#         """, unsafe_allow_html=True)

# st.write("""Created with ❤️ by <a href="https://github.com/gpsworld">gpsworld</a>""", unsafe_allow_html=True)

