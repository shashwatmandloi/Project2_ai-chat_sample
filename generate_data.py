import json
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

SAMPLE_JDS = [
    {"id": "JD01", "company": "NexaCloud", "role": "Backend Python Developer", "cgpa": 7.0, "branch": "CSE, IT, ECE", "skills": ["Python", "Django", "PostgreSQL", "REST API", "Docker"], "summary": "Build scalable backend microservices using Django and PostgreSQL. Experience with REST API design and Docker containerization required."},
    {"id": "JD02", "company": "NexaCloud", "role": "Cloud DevOps Intern", "cgpa": 6.5, "branch": "CSE, IT, ECE, EEE", "skills": ["Linux", "Docker", "Kubernetes", "CI/CD", "Terraform"], "summary": "Assist in automating CI/CD pipelines, managing Kubernetes clusters, and writing Infrastructure as Code using Terraform on Linux."},
    {"id": "JD03", "company": "DataPulse AI", "role": "GenAI Engineer", "cgpa": 7.5, "branch": "CSE, IT, AI/ML", "skills": ["Python", "RAG", "LangChain", "ChromaDB", "FastAPI"], "summary": "Develop Retrieval-Augmented Generation (RAG) chatbots using LangChain, vector databases like ChromaDB, and deploy via FastAPI."},
    {"id": "JD04", "company": "DataPulse AI", "role": "Data Analyst", "cgpa": 6.5, "branch": "All Branches", "skills": ["SQL", "Python", "Pandas", "Power BI", "Excel"], "summary": "Analyze business KPIs, write complex SQL queries, clean data with Pandas, and build interactive dashboards in Power BI."},
    {"id": "JD05", "company": "FinEdge Systems", "role": "Java Backend Engineer", "cgpa": 7.0, "branch": "CSE, IT", "skills": ["Java", "Spring Boot", "MySQL", "Kafka", "Microservices"], "summary": "Design high-throughput payment services using Java, Spring Boot, and Apache Kafka with MySQL storage."},
    {"id": "JD06", "company": "FinEdge Systems", "role": "Frontend React Developer", "cgpa": 6.0, "branch": "All Branches", "skills": ["JavaScript", "React", "TypeScript", "HTML", "CSS"], "summary": "Create responsive fintech dashboards using React, TypeScript, and modern state management."},
    {"id": "JD07", "company": "CyberShield", "role": "SOC Analyst", "cgpa": 6.5, "branch": "CSE, IT, Cybersecurity", "skills": ["SIEM", "Networking", "Linux", "OWASP", "Python"], "summary": "Monitor security alerts using SIEM tools, analyze network traffic, and understand OWASP Top 10 vulnerabilities."},
    {"id": "JD08", "company": "AeroByte", "role": "Embedded Systems Intern", "cgpa": 7.0, "branch": "ECE, EEE, CSE", "skills": ["C", "C++", "RTOS", "I2C", "SPI"], "summary": "Write firmware in C/C++ for ARM microcontrollers using RTOS and serial communication protocols like I2C and SPI."},
    {"id": "JD09", "company": "ShopSphere", "role": "Full Stack MERN Developer", "cgpa": 6.5, "branch": "CSE, IT", "skills": ["MongoDB", "Express", "React", "Node.js", "GraphQL"], "summary": "Build end-to-end e-commerce features on the MERN stack and optimize data fetching with GraphQL."},
    {"id": "JD10", "company": "ShopSphere", "role": "QA Automation Engineer", "cgpa": 6.0, "branch": "All Branches", "skills": ["Selenium", "Python", "Pytest", "API Testing", "Git"], "summary": "Automate UI regression tests with Selenium and write API test suites using Python and Pytest."},
    {"id": "JD11", "company": "HealthSync", "role": "ML Engineer", "cgpa": 7.5, "branch": "CSE, IT, AI/ML", "skills": ["Python", "PyTorch", "Scikit-learn", "NLP", "MLOps"], "summary": "Train predictive healthcare models using PyTorch and Scikit-learn, and track experiments with MLOps best practices."},
    {"id": "JD12", "company": "HealthSync", "role": "Mobile Flutter Developer", "cgpa": 6.5, "branch": "CSE, IT, ECE", "skills": ["Flutter", "Dart", "Firebase", "REST API", "Git"], "summary": "Build cross-platform patient tracking mobile apps using Flutter, Dart, and Firebase authentication."},
    {"id": "JD13", "company": "LogiTrack", "role": "Data Engineer", "cgpa": 7.0, "branch": "CSE, IT, AI/ML", "skills": ["SQL", "Python", "Apache Spark", "Airflow", "ETL"], "summary": "Build batch and streaming ETL pipelines using Apache Spark and orchestrate workflows with Apache Airflow."},
    {"id": "JD14", "company": "LogiTrack", "role": "Product Analyst", "cgpa": 6.5, "branch": "All Branches", "skills": ["SQL", "A/B Testing", "Tableau", "Excel", "Statistics"], "summary": "Partner with product managers to run A/B tests, analyze funnel drop-offs using SQL, and visualize metrics in Tableau."},
    {"id": "JD15", "company": "QuantumGrid", "role": "Site Reliability Engineer", "cgpa": 7.2, "branch": "CSE, IT, ECE", "skills": ["Linux", "Prometheus", "Grafana", "Go", "Kubernetes"], "summary": "Improve system reliability using Prometheus and Grafana monitoring, automate ops in Go, and manage Kubernetes."},
    {"id": "JD16", "company": "EduSpark", "role": "Django Web Developer", "cgpa": 6.0, "branch": "All Branches", "skills": ["Python", "Django", "SQL", "HTML", "Redis"], "summary": "Build learning management features using Django, optimize queries with SQL, and implement caching with Redis."},
    {"id": "JD17", "company": "EduSpark", "role": "UI/UX & Frontend Intern", "cgpa": 6.0, "branch": "All Branches", "skills": ["Figma", "HTML", "CSS", "JavaScript", "Accessibility"], "summary": "Design wireframes in Figma and translate them into accessible, responsive web pages."},
    {"id": "JD18", "company": "VoltMobility", "role": "IoT Backend Developer", "cgpa": 6.8, "branch": "CSE, IT, ECE, EEE", "skills": ["Python", "MQTT", "FastAPI", "Time-Series DB", "Docker"], "summary": "Ingest EV telemetry via MQTT into time-series databases and expose APIs using FastAPI."},
    {"id": "JD19", "company": "VoltMobility", "role": "Computer Vision Intern", "cgpa": 7.5, "branch": "CSE, IT, AI/ML, ECE", "skills": ["Python", "OpenCV", "YOLO", "PyTorch", "Linear Algebra"], "summary": "Develop real-time object detection pipelines using OpenCV, YOLO, and PyTorch."},
    {"id": "JD20", "company": "TrustBank Tech", "role": "Database Administrator Intern", "cgpa": 6.8, "branch": "CSE, IT", "skills": ["PostgreSQL", "Oracle", "SQL Tuning", "Backup & Recovery", "Linux"], "summary": "Maintain relational databases, optimize slow SQL queries, and manage automated backup and recovery."},
    {"id": "JD21", "company": "MediaStream", "role": "Distributed Systems Intern", "cgpa": 7.5, "branch": "CSE, IT", "skills": ["Go", "gRPC", "Docker", "Redis", "System Design"], "summary": "Work on low-latency video streaming services using Go, gRPC, and distributed caching with Redis."},
    {"id": "JD22", "company": "GreenOps", "role": "Technical Support Engineer", "cgpa": 6.0, "branch": "All Branches", "skills": ["SQL", "Linux", "Networking", "REST API", "Communication"], "summary": "Troubleshoot customer API integrations, inspect logs on Linux, and run diagnostic SQL queries."},
]


def create_files():
    with open("sample_jds.json", "w", encoding="utf-8") as f:
        json.dump(SAMPLE_JDS, f, indent=2)

    pdf_file = "company_faq_eligibility.pdf"
    c = canvas.Canvas(pdf_file, pagesize=letter)
    width, height = letter

    lines = [
        "CAMPUS PLACEMENT & ELIGIBILITY FAQ (2026-2027)",
        "--------------------------------------------------",
        "1. General Eligibility Rules:",
        "   - Minimum CGPA depends on the specific Job Description (ranges from 6.0 to 7.5).",
        "   - Students must have zero active backlogs at the time of application.",
        "   - Only students with at least 75% attendance in placement prep sessions are eligible.",
        "",
        "2. Application & Offer Policy:",
        "   - A student may apply to up to 5 roles concurrently.",
        "   - Once a student receives a final offer, they cannot sit for further drives in the same tier.",
        "   - Gap year policy: Maximum 1 year gap is permitted between 12th grade and degree.",
        "",
        "3. Interview Process Overview:",
        "   - Round 1: Online Assessment (DSA / SQL / Aptitude depending on role).",
        "   - Round 2: Technical Interview focusing on projects, core CS, and JD skills.",
        "   - Round 3: HR & Cultural Fit discussion.",
        "",
        "4. Important Restrictions on Unpublished Information:",
        "   - Salary packages (CTC/stipends) are NOT published in this FAQ or in the sample JDs.",
        "   - Exact interview dates, venue rooms, and shortlist release dates are NOT finalized in this document.",
        "   - Always refer students to the official Placement Cell portal for CTC and scheduling.",
    ]

    y = height - 60
    c.setFont("Helvetica", 11)
    for line in lines:
        c.drawString(50, y, line)
        y -= 20

    c.save()
    print("Created sample_jds.json (22 JDs) and company_faq_eligibility.pdf successfully!")


if __name__ == "__main__":
    create_files()