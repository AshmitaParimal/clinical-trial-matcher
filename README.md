# Clinical Trial Matcher

## MedQuest Trials: 
- AI-Powered Clinical Trial Research Discovery Platform that helps users explore clinical trials relevant to a medical condition or research interest.

## Problem: 
- Finding relevant clinical trials can be difficult because trial information is spread across large databases, descriptions contain technical language, and searching only by keywords can miss studies that discuss the same topic differently.

## Solution/Project Overview: 
- MedQuest Trials integrates semantic search, structured filtering, data preprocessing and cleaning, Retrieval-Augmented Generation (**RAG**), and a **ChromaDB** vector database with Google **Gemini (LLM)** via Google **GenAI** SDK (**RestAPI**) to deliver contextual, AI-generated explanations—making clinical-trial information easier to discover, evaluate, compare, and understand.

## Technical Stack

- **Python:** Core application logic, data processing and backend development.
- **Streamlit:** Interactive web application and dashboard development.
- **ClinicalTrials.gov API v2:** REST API integration and clinical-trial data retrieval.
- **Pandas:** Data preprocessing, cleaning and structuring.
- **Sentence Transformers (`all-MiniLM-L6-v2`):** NLP, text embeddings and semantic representation.
- **ChromaDB:** Vector database storage and similarity-based retrieval.
- **Google Gemini API:** LLM integration and RAG-based contextual explanations.
- **Requests:** API communication and retrieval of study contact information.
- **Altair:** Data visualisation and interactive charts.
- **python-dotenv:** Environment variable and API credential management.

## Skills Demonstrated

- Python programming and application development
- REST API integration and JSON data handling
- Data cleaning and preprocessing
- Natural Language Processing (NLP)
- Text embeddings and semantic similarity search
- Vector databases and information retrieval
- Retrieval-Augmented Generation (RAG)
- Large Language Model (LLM) API integration
- Prompt engineering and contextual response generation
- Interactive dashboard development
- Data visualisation
- Environment and API key management

## Screenshots

### Home
![Home page](screenshots/home.png)

### Trial search
![Trial search results](screenshots/FindTrial_1.png)
![Trial search results](screenshots/FindTrial_2.png)

### Research overview
![Research overview charts](screenshots/overview1.png)
![Research overview charts](screenshots/overview2.png)

### Browses all trials
![Explore all trials](screenshots/ExploreTrials.png)

Dataset:

The application currently uses a curated sample of up to 500 diabetes-related clinical-trial records retrieved from ClinicalTrials.gov.

The dataset is a limited sample, not the complete ClinicalTrials.gov database. Study information and recruitment status may change, so users should consult the official records for the latest information.

Official data source: ClinicalTrials.gov