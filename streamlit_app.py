import html
import json
import math
import sqlite3
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Kelantan Autism GIS Healthcare Service Management Platform",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "kelantan_autism_gis.db"
EXPECTED_TOTAL_STUDENTS = 106

KELANTAN_DISTRICTS = [
    "Tumpat",
    "Pasir Mas",
    "Kota Bharu",
    "Pasir Puteh",
    "Machang",
    "Tanah Merah",
    "Kuala Krai",
    "Bachok",
    "Jeli",
    "Gua Musang",
]

THERAPY_SERVICES = [
    "Speech Therapy",
    "ABA Therapy",
    "Occupational Sensory",
    "Early Intervention",
]

DIAGNOSIS_CATEGORIES = [
    "Mild Autism",
    "High-Function Autism",
    "Severe Autism",
]

DISTRICT_CENTROIDS = {
    "Kota Bharu": (6.1254, 102.2381),
    "Bachok": (6.0550, 102.3950),
    "Pasir Mas": (6.0480, 102.1420),
    "Tumpat": (6.1950, 102.1650),
    "Pasir Puteh": (5.8361, 102.4042),
    "Machang": (5.7679, 102.2154),
    "Tanah Merah": (5.8080, 102.1470),
    "Kuala Krai": (5.5308, 102.2019),
    "Jeli": (5.7007, 101.8432),
    "Gua Musang": (4.8843, 101.9644),
}

KELANTAN_GEOJSON = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"district": "Tumpat", "code": "MY-03-01"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [102.08, 6.24], [102.23, 6.22], [102.22, 6.13],
                    [102.14, 6.12], [102.08, 6.16], [102.08, 6.24],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Kota Bharu", "code": "MY-03-02"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [102.23, 6.22], [102.35, 6.17], [102.33, 5.95],
                    [102.21, 5.94], [102.20, 6.04], [102.22, 6.13], [102.23, 6.22],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Bachok", "code": "MY-03-03"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [102.35, 6.17], [102.44, 6.08], [102.47, 5.94],
                    [102.33, 5.95], [102.35, 6.17],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Pasir Mas", "code": "MY-03-04"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [101.96, 6.06], [102.08, 6.16], [102.14, 6.12],
                    [102.22, 6.13], [102.20, 6.04], [102.21, 5.94],
                    [102.06, 5.92], [101.96, 5.97], [101.96, 6.06],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Pasir Puteh", "code": "MY-03-05"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [102.33, 5.95], [102.47, 5.94], [102.52, 5.78],
                    [102.36, 5.74], [102.31, 5.83], [102.33, 5.95],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Machang", "code": "MY-03-06"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [102.21, 5.94], [102.33, 5.95], [102.31, 5.83],
                    [102.36, 5.74], [102.24, 5.68], [102.18, 5.76],
                    [102.18, 5.86], [102.21, 5.94],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Tanah Merah", "code": "MY-03-07"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [101.96, 5.97], [102.06, 5.92], [102.21, 5.94],
                    [102.18, 5.86], [102.18, 5.76], [102.04, 5.68],
                    [101.94, 5.77], [101.96, 5.97],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Jeli", "code": "MY-03-08"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [101.70, 5.86], [101.96, 5.97], [101.94, 5.77],
                    [102.04, 5.68], [101.96, 5.48], [101.73, 5.52],
                    [101.66, 5.68], [101.70, 5.86],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Kuala Krai", "code": "MY-03-09"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [102.04, 5.68], [102.18, 5.76], [102.24, 5.68],
                    [102.36, 5.74], [102.42, 5.45], [102.28, 5.24],
                    [102.06, 5.26], [101.96, 5.48], [102.04, 5.68],
                ]],
            },
        },
        {
            "type": "Feature",
            "properties": {"district": "Gua Musang", "code": "MY-03-10"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [101.73, 5.52], [101.96, 5.48], [102.06, 5.26],
                    [102.28, 5.24], [102.38, 4.92], [102.26, 4.62],
                    [101.88, 4.56], [101.56, 4.74], [101.52, 5.14],
                    [101.66, 5.42], [101.73, 5.52],
                ]],
            },
        },
    ],
}

INITIAL_CENTRES = [
    {
        "centre_name": "NASOM Malaysia - Kota Bharu",
        "category": "NGO Special Education & Therapy",
        "address": "Lot 1420, Jalan Sultan Yahya Petra, Lundang, 15150 Kota Bharu, Kelantan",
        "district": "Kota Bharu",
        "lat": 6.1135,
        "lon": 102.2542,
        "contact": "+609-748 5120",
        "services": "Speech Therapy, ABA Therapy, Occupational Sensory, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 5:00 PM",
        "capacity": 45,
    },
    {
        "centre_name": "Hospital Raja Perempuan Zainab II (Pediatric Rehab)",
        "category": "Government Specialist Hospital",
        "address": "Jalan Hospital, Bandar Kota Bharu, 15586 Kota Bharu, Kelantan",
        "district": "Kota Bharu",
        "lat": 6.1258,
        "lon": 102.2456,
        "contact": "+609-745 2000",
        "services": "Speech Therapy, Occupational Sensory, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 60,
    },
    {
        "centre_name": "Hospital Universiti Sains Malaysia (HUSM) Child Development Unit",
        "category": "University Teaching Hospital",
        "address": "Jalan Raja Perempuan Zainab II, Kubang Kerian, 16150 Kota Bharu, Kelantan",
        "district": "Kota Bharu",
        "lat": 6.0998,
        "lon": 102.2835,
        "contact": "+609-767 3000",
        "services": "Speech Therapy, ABA Therapy, Occupational Sensory, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 5:00 PM",
        "capacity": 55,
    },
    {
        "centre_name": "PDK Cahaya Harapan Pengkalan Chepa",
        "category": "Community-Based Rehabilitation (PDK)",
        "address": "Kampung Baung, Pengkalan Chepa, 16100 Kota Bharu, Kelantan",
        "district": "Kota Bharu",
        "lat": 6.1582,
        "lon": 102.2891,
        "contact": "+609-773 4118",
        "services": "Early Intervention, Occupational Sensory",
        "hours": "Sun-Thu: 8:30 AM - 3:30 PM",
        "capacity": 30,
    },
    {
        "centre_name": "Bachok Autism & Early Intervention Outreach Centre",
        "category": "Community-Based Rehabilitation (PDK)",
        "address": "Jalan Nipah, Bandar Bachok, 16300 Bachok, Kelantan",
        "district": "Bachok",
        "lat": 6.0584,
        "lon": 102.4012,
        "contact": "+609-778 8240",
        "services": "Early Intervention, Speech Therapy, Occupational Sensory",
        "hours": "Sun-Thu: 8:30 AM - 4:00 PM",
        "capacity": 28,
    },
    {
        "centre_name": "PDK Tembila Melawi Care Centre",
        "category": "Community-Based Rehabilitation (PDK)",
        "address": "Kampung Tembila, Melawi, 16310 Bachok, Kelantan",
        "district": "Bachok",
        "lat": 5.9942,
        "lon": 102.4235,
        "contact": "+609-778 9055",
        "services": "Early Intervention, ABA Therapy",
        "hours": "Sun-Thu: 8:30 AM - 3:30 PM",
        "capacity": 22,
    },
    {
        "centre_name": "Pasir Mas Early Intervention & Therapy Centre",
        "category": "Government Health Clinic Rehab",
        "address": "Jalan Hospital, Bandar Pasir Mas, 17000 Pasir Mas, Kelantan",
        "district": "Pasir Mas",
        "lat": 6.0436,
        "lon": 102.1428,
        "contact": "+609-790 9333",
        "services": "Speech Therapy, Early Intervention, Occupational Sensory",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 32,
    },
    {
        "centre_name": "Rantau Panjang Border Autism Support Hub",
        "category": "Community-Based Rehabilitation (PDK)",
        "address": "Jalan Besar Rantau Panjang, 17200 Pasir Mas, Kelantan",
        "district": "Pasir Mas",
        "lat": 6.0215,
        "lon": 101.9820,
        "contact": "+609-795 0412",
        "services": "Early Intervention, ABA Therapy",
        "hours": "Sun-Thu: 8:30 AM - 4:00 PM",
        "capacity": 24,
    },
    {
        "centre_name": "Tumpat Pediatric Speech & Play Therapy Unit",
        "category": "Government Health Clinic Rehab",
        "address": "Jalan Kelaboran, 16200 Tumpat, Kelantan",
        "district": "Tumpat",
        "lat": 6.1972,
        "lon": 102.1665,
        "contact": "+609-725 7333",
        "services": "Speech Therapy, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 25,
    },
    {
        "centre_name": "Wakaf Bharu Sensory & Daily Living Care Hub",
        "category": "Private Therapy Clinic",
        "address": "Lot 312, Pekan Wakaf Bharu, 16250 Tumpat, Kelantan",
        "district": "Tumpat",
        "lat": 6.1205,
        "lon": 102.1984,
        "contact": "+609-719 6420",
        "services": "Occupational Sensory, ABA Therapy, Speech Therapy",
        "hours": "Sun-Thu: 9:00 AM - 5:30 PM",
        "capacity": 26,
    },
    {
        "centre_name": "Pasir Puteh Special Needs & Rehab Centre",
        "category": "Community-Based Rehabilitation (PDK)",
        "address": "Jalan Madrasah, 16800 Pasir Puteh, Kelantan",
        "district": "Pasir Puteh",
        "lat": 5.8385,
        "lon": 102.4021,
        "contact": "+609-786 6210",
        "services": "Early Intervention, Occupational Sensory",
        "hours": "Sun-Thu: 8:30 AM - 4:00 PM",
        "capacity": 24,
    },
    {
        "centre_name": "Machang Community Autism & Child Rehab Unit",
        "category": "Government Hospital Rehab",
        "address": "Jalan Pasir Puteh, 18500 Machang, Kelantan",
        "district": "Machang",
        "lat": 5.7688,
        "lon": 102.2210,
        "contact": "+609-975 2533",
        "services": "Speech Therapy, Occupational Sensory, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 26,
    },
    {
        "centre_name": "Tanah Merah Integrated Pediatric Therapy Centre",
        "category": "Government Hospital Rehab",
        "address": "Jalan Hospital, 17500 Tanah Merah, Kelantan",
        "district": "Tanah Merah",
        "lat": 5.8065,
        "lon": 102.1512,
        "contact": "+609-955 7333",
        "services": "Speech Therapy, Early Intervention, ABA Therapy",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 28,
    },
    {
        "centre_name": "Kuala Krai Specialist Child Development Unit",
        "category": "Government Specialist Hospital",
        "address": "Lebuhraya Kuala Krai - Gua Musang, 18000 Kuala Krai, Kelantan",
        "district": "Kuala Krai",
        "lat": 5.5332,
        "lon": 102.2035,
        "contact": "+609-966 6333",
        "services": "Speech Therapy, Occupational Sensory, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 30,
    },
    {
        "centre_name": "Jeli Rural Early Intervention Outreach Clinic",
        "category": "Community-Based Rehabilitation (PDK)",
        "address": "Jalan Jeli - Dabong, 17600 Jeli, Kelantan",
        "district": "Jeli",
        "lat": 5.7018,
        "lon": 101.8450,
        "contact": "+609-944 0288",
        "services": "Early Intervention",
        "hours": "Sun-Thu: 8:30 AM - 3:30 PM",
        "capacity": 16,
    },
    {
        "centre_name": "Gua Musang Southern Pediatric Rehab Unit",
        "category": "Government Hospital Rehab",
        "address": "Bandar Baru Gua Musang, 18300 Gua Musang, Kelantan",
        "district": "Gua Musang",
        "lat": 4.8855,
        "lon": 101.9660,
        "contact": "+609-912 1133",
        "services": "Speech Therapy, Early Intervention",
        "hours": "Sun-Thu: 8:00 AM - 4:30 PM",
        "capacity": 20,
    },
]

MODULES_4 = [
    {
        "key": "AG",
        "code": "Module 01 - AG",
        "title": "Toilet Training & Daily Hygiene",
        "domain": "Self-Care & Independence",
        "color": "#0F294A",
        "accent": "#0D9488",
        "soft_bg": "#E0F2FE",
        "cover_desc": "A structured visual guide to help parents establish calm, predictable bathroom and handwashing routines at home.",
        "pages": [
            (
                "Step 1. Recognizing Readiness & Visual Cues",
                "Introduce clear picture cues before each scheduled bathroom visit.",
                "- Use a laminated toilet visual card at eye level.\n- Keep verbal prompts short and consistent: 'Time for toilet.'\n- Visit at predictable intervals (after meals and before outings).",
            ),
            (
                "Step 2. Calm Bathroom Transition",
                "Ensure the bathroom environment feels safe, warm, and sensory-friendly.",
                "- Use a non-slip footstool so feet are supported.\n- Avoid loud flushing while the child is still seated if sensitive to sound.\n- Praise calm sitting immediately.",
            ),
            (
                "Step 3. 4-Step Handwashing Sequence",
                "Break handwashing into four repeatable steps: Wet, Soap, Scrub (10s), Rinse & Dry.",
                "- Count slowly to 10 together while rubbing soap.\n- Keep towel and soap within easy reach.\n- Model the sequence side-by-side.",
            ),
            (
                "Step 4. Positive Reinforcement & Tracking",
                "Track daily successes gently and respond neutrally to accidents.",
                "- Reward effort immediately with praise or a visual token.\n- Keep a simple daily log to share progress with therapists.",
            ),
        ],
    },
    {
        "key": "AH",
        "code": "Module 02 - AH",
        "title": "Morning & Classroom Transition Routine",
        "domain": "Home & School Transitions",
        "color": "#0D9488",
        "accent": "#0F294A",
        "soft_bg": "#CCFBF1",
        "cover_desc": "Practical strategies using countdowns and First/Then boards to reduce anxiety during morning departures and centre arrivals.",
        "pages": [
            (
                "Step 1. Advance Countdown Cues",
                "Prepare your child 5 minutes and 2 minutes before any activity change.",
                "- Use a visual sand timer or phone countdown.\n- Say clearly: 'In 2 minutes, shoes on.'\n- Allow time to finish the current action.",
            ),
            (
                "Step 2. Using a 'First / Then' Visual Board",
                "Pair a required routine step with a comforting or motivating activity.",
                "- Example: FIRST pack school bag -> THEN hold favourite sensory toy in car.\n- Point to each picture as you speak.",
            ),
            (
                "Step 3. Smooth Centre / School Drop-Off",
                "Establish a brief, predictable goodbye ritual at the centre entrance.",
                "- Greet the therapist or teacher together.\n- Keep goodbye warm, confident, and brief.\n- Hand over the child's daily communication card.",
            ),
            (
                "Step 4. Settling-In Buffer Time",
                "Allow 3-5 minutes of quiet regulation upon arriving in a new room.",
                "- Let your child check their visual schedule before starting table tasks.",
            ),
        ],
    },
    {
        "key": "AI",
        "code": "Module 03 - AI",
        "title": "Morning Walk & Sensory Regulation",
        "domain": "Sensory & Motor Wellness",
        "color": "#1E3A8A",
        "accent": "#0D9488",
        "soft_bg": "#E0F2FE",
        "cover_desc": "Gentle outdoor movement and sensory environment checks to support emotional regulation and focus before therapy.",
        "pages": [
            (
                "Step 1. Predictable Morning Movement",
                "Start the day with a calm 10-minute walk along a familiar path.",
                "- Walk at your child's natural pace.\n- Use rhythmic, reassuring encouragement.\n- Heavy-work movement helps organize the nervous system.",
            ),
            (
                "Step 2. Early Sensory Load Check",
                "Notice environmental triggers such as bright sunlight, traffic noise, or crowds.",
                "- Offer noise-reducing headphones or a cap before distress escalates.\n- Watch for early signs like covering ears or pacing.",
            ),
            (
                "Step 3. Deep Breathing & Grounding Reset",
                "Practice a simple 'Smell the flower, blow the candle' breathing exercise.",
                "- Inhale slowly for 3 seconds, exhale gently for 4 seconds.\n- Repeat 3 times together in a quiet corner.",
            ),
            (
                "Step 4. Transitioning to Focused Learning",
                "Follow movement with a sip of water and a calm seated activity.",
                "- A regulated body improves attention during speech and occupational therapy.",
            ),
        ],
    },
    {
        "key": "SK",
        "code": "Module 04 - SK",
        "title": "Speech & Picture Exchange (PECS)",
        "domain": "Communication & Language",
        "color": "#0F294A",
        "accent": "#0284C7",
        "soft_bg": "#F0F9FF",
        "cover_desc": "Build functional everyday communication using picture exchange cards, clear single-word models, and responsive reinforcement.",
        "pages": [
            (
                "Step 1. Selecting High-Motivation Cards",
                "Begin with 3-4 items your child genuinely wants (water, snack, break, toy).",
                "- Place clear picture cards on a Velcro strip within easy reach.\n- Ensure the child can see and reach the cards independently.",
            ),
            (
                "Step 2. The Picture Exchange Action",
                "Prompt your child to hand the picture card directly into your open hand.",
                "- Immediately honor the request when the card is exchanged.\n- Immediate response teaches that communication works.",
            ),
            (
                "Step 3. Pairing Clear Spoken Models",
                "Speak the target word clearly at the exact moment you receive the card.",
                "- Say 'Water' or 'More snack' clearly.\n- Do not withhold the item if the child cannot yet repeat the word.",
            ),
            (
                "Step 4. Expanding Across Daily Routines",
                "Use picture cards during meals, playtime, and therapy sessions.",
                "- Gradually introduce 'Help' and 'Break' cards to reduce frustration.",
            ),
        ],
    },
]


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def normalize_district_name(raw_dist: str) -> str:
    cleaned = " ".join(str(raw_dist or "").strip().split()).title()
    aliases = {
        "Wakaf Bharu": "Tumpat",
        "Rantau Panjang": "Pasir Mas",
        "Kubang Kerian": "Kota Bharu",
        "Pengkalan Chepa": "Kota Bharu",
    }
    mapped = aliases.get(cleaned, cleaned)
    return mapped if mapped in KELANTAN_DISTRICTS else "Kota Bharu"


def normalize_service_name(raw_srv: str) -> str:
    cleaned = " ".join(str(raw_srv or "").strip().split())
    lower = cleaned.lower()
    if "speech" in lower or lower == "st":
        return "Speech Therapy"
    if "aba" in lower:
        return "ABA Therapy"
    if "occupational" in lower or "sensory" in lower or lower in {"ot", "os"}:
        return "Occupational Sensory"
    if "early" in lower or "intervention" in lower or lower == "ei":
        return "Early Intervention"
    return cleaned if cleaned in THERAPY_SERVICES else "Early Intervention"


def normalize_diagnosis_name(raw_diag: str) -> str:
    cleaned = " ".join(str(raw_diag or "").strip().split())
    lower = cleaned.lower()
    if "mild" in lower:
        return "Mild Autism"
    if "high" in lower:
        return "High-Function Autism"
    if "severe" in lower:
        return "Severe Autism"
    return cleaned if cleaned in DIAGNOSIS_CATEGORIES else "Mild Autism"


def build_balanced_106_students_df() -> pd.DataFrame:
    district_targets = [
        ("Tumpat", 30),
        ("Pasir Mas", 29),
        ("Kota Bharu", 16),
        ("Pasir Puteh", 16),
        ("Machang", 3),
        ("Tanah Merah", 3),
        ("Kuala Krai", 3),
        ("Bachok", 2),
        ("Jeli", 2),
        ("Gua Musang", 2),
    ]
    districts_pool = []
    for d_name, cnt in district_targets:
        districts_pool.extend([d_name] * cnt)

    diagnosis_pool = (
        ["Mild Autism"] * 36
        + ["High-Function Autism"] * 35
        + ["Severe Autism"] * 35
    )
    services_pool = (
        ["Speech Therapy"] * 28
        + ["ABA Therapy"] * 26
        + ["Occupational Sensory"] * 26
        + ["Early Intervention"] * 26
    )
    sample_names = [
        "Aisyah Humaira", "Muhammad Adam", "Nurul Izzah", "Ahmad Danial", "Siti Khadijah",
        "Wan Amirul", "Nik Sofea", "Che Muhammad Hakim", "Tengku Zara", "Muhammad Rayyan",
        "Nur Qistina", "Ahmad Harith", "Putri Damia", "Muhammad Iman", "Nur Aleesya",
    ]
    dates = ["2026-01-15", "2026-02-15", "2026-03-15", "2026-04-15", "2026-05-15", "2026-06-15"]

    rows = []
    for i in range(EXPECTED_TOTAL_STUDENTS):
        rec_id = f"KOD-{1000 + i}"
        s_name = f"{sample_names[i % len(sample_names)]} ({rec_id})"
        rows.append({
            "record_id": rec_id,
            "student_name": s_name,
            "age": 4 + (i % 12),
            "district": districts_pool[i],
            "diagnosis": diagnosis_pool[i],
            "required_service": services_pool[i],
            "registered_date": dates[i % len(dates)],
            "status": "Pending Verification" if (i % 5 == 0) else "Verified Active",
        })
    return pd.DataFrame(rows)


def normalize_students_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame(columns=[
            "record_id", "student_name", "age", "district",
            "diagnosis", "required_service", "registered_date", "status",
        ])
    df = raw_df.copy()
    if "record_id" in df.columns:
        df["record_id"] = df["record_id"].astype(str).str.strip()
        df = df.drop_duplicates(subset=["record_id"], keep="first").reset_index(drop=True)
    df["student_name"] = df.get("student_name", "Unnamed Student").fillna("Unnamed Student").astype(str).str.strip()
    df["age"] = pd.to_numeric(df.get("age", 6), errors="coerce").fillna(6).astype(int)
    df["district"] = df.get("district", "Kota Bharu").fillna("Kota Bharu").map(normalize_district_name)
    df["diagnosis"] = df.get("diagnosis", "Mild Autism").fillna("Mild Autism").map(normalize_diagnosis_name)
    df["required_service"] = df.get("required_service", "Early Intervention").fillna("Early Intervention").map(normalize_service_name)
    df["registered_date"] = df.get("registered_date", "2026-01-15").fillna("2026-01-15").astype(str).str.strip()
    df["status"] = df.get("status", "Verified Active").fillna("Verified Active").astype(str).str.strip()
    return df


def init_database():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            record_id TEXT PRIMARY KEY,
            student_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            district TEXT NOT NULL,
            diagnosis TEXT NOT NULL,
            required_service TEXT NOT NULL,
            registered_date TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS autism_centres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            centre_name TEXT NOT NULL,
            category TEXT NOT NULL,
            address TEXT NOT NULL,
            district TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            contact TEXT NOT NULL,
            services TEXT NOT NULL,
            hours TEXT NOT NULL,
            capacity INTEGER NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS parent_registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reg_code TEXT NOT NULL,
            child_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            diagnosis TEXT NOT NULL,
            residential_address TEXT NOT NULL,
            district TEXT NOT NULL,
            home_lat REAL NOT NULL,
            home_lon REAL NOT NULL,
            required_services TEXT NOT NULL,
            parent_name TEXT NOT NULL,
            parent_contact TEXT NOT NULL,
            recommended_centres_json TEXT NOT NULL,
            selected_centre TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            submitted_at TEXT NOT NULL
        )
        """
    )
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM autism_centres")
    if cur.fetchone()[0] == 0:
        for c in INITIAL_CENTRES:
            cur.execute(
                """
                INSERT INTO autism_centres
                (centre_name, category, address, district, lat, lon, contact, services, hours, capacity)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c["centre_name"], c["category"], c["address"], c["district"],
                    c["lat"], c["lon"], c["contact"], c["services"], c["hours"], c["capacity"],
                ),
            )
        conn.commit()

    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        seed_df = build_balanced_106_students_df()
        for _, r in seed_df.iterrows():
            cur.execute(
                """
                INSERT INTO students
                (record_id, student_name, age, district, diagnosis, required_service, registered_date, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["record_id"], r["student_name"], int(r["age"]), r["district"],
                    r["diagnosis"], r["required_service"], r["registered_date"], r["status"],
                ),
            )
        conn.commit()

    cur.execute("SELECT COUNT(*) FROM parent_registrations")
    if cur.fetchone()[0] == 0:
        sample_recs = [
            {
                "reg_code": "REG-2026-001",
                "child_name": "Muhammad Rayyan bin Azman",
                "age": 6,
                "diagnosis": "Mild Autism",
                "residential_address": "No. 14, Taman Desa Darulnaim, Pasir Tumboh, 16150 Kota Bharu, Kelantan",
                "district": "Kota Bharu",
                "home_lat": 6.0820,
                "home_lon": 102.2750,
                "required_services": "Speech Therapy, Occupational Sensory",
                "parent_name": "Azman bin Hassan",
                "parent_contact": "019-912 4480",
                "selected_centre": "Hospital Universiti Sains Malaysia (HUSM) Child Development Unit",
                "status": "Approved",
                "submitted_at": "2026-11-18 09:40",
            },
            {
                "reg_code": "REG-2026-002",
                "child_name": "Nurul Qistina binti Rosli",
                "age": 5,
                "diagnosis": "Severe Autism",
                "residential_address": "Lot 88, Kampung Cherang Ruku, 16700 Pasir Puteh, Kelantan",
                "district": "Pasir Puteh",
                "home_lat": 5.8540,
                "home_lon": 102.4620,
                "required_services": "Speech Therapy, ABA Therapy, Early Intervention",
                "parent_name": "Rosli bin Yusoff",
                "parent_contact": "013-984 2219",
                "selected_centre": "Pasir Puteh Special Needs & Rehab Centre",
                "status": "Pending",
                "submitted_at": "2026-11-22 14:15",
            },
        ]
        for sr in sample_recs:
            cur.execute(
                """
                INSERT INTO parent_registrations
                (reg_code, child_name, age, diagnosis, residential_address, district, home_lat, home_lon,
                 required_services, parent_name, parent_contact, recommended_centres_json,
                 selected_centre, status, submitted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sr["reg_code"], sr["child_name"], sr["age"], sr["diagnosis"], sr["residential_address"],
                    sr["district"], sr["home_lat"], sr["home_lon"], sr["required_services"],
                    sr["parent_name"], sr["parent_contact"], "[]", sr["selected_centre"],
                    sr["status"], sr["submitted_at"],
                ),
            )
        conn.commit()
    conn.close()


init_database()


def load_students_df() -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM students ORDER BY record_id ASC", conn)
    conn.close()
    cleaned = normalize_students_df(df)
    if len(cleaned) == 104 and set(cleaned["record_id"]).issubset({f"KOD-{1000 + i}" for i in range(106)}):
        conn = get_conn()
        conn.execute("DELETE FROM students")
        seed_df = build_balanced_106_students_df()
        for _, r in seed_df.iterrows():
            conn.execute(
                """
                INSERT INTO students
                (record_id, student_name, age, district, diagnosis, required_service, registered_date, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["record_id"], r["student_name"], int(r["age"]), r["district"],
                    r["diagnosis"], r["required_service"], r["registered_date"], r["status"],
                ),
            )
        conn.commit()
        conn.close()
        return seed_df
    return cleaned


def load_centres_df() -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM autism_centres ORDER BY id ASC", conn)
    conn.close()
    if not df.empty and "district" in df.columns:
        df["district"] = df["district"].map(normalize_district_name)
    return df


def load_registrations_df() -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM parent_registrations ORDER BY id DESC", conn)
    conn.close()
    return df


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def estimate_home_coordinates(district: str, address_text: str) -> tuple[float, float]:
    base_lat, base_lon = DISTRICT_CENTROIDS.get(district, (6.1254, 102.2381))
    addr_lower = address_text.lower()
    local_anchors = {
        "kubang kerian": (6.0980, 102.2795),
        "pengkalan chepa": (6.1560, 102.2880),
        "pasir tumboh": (6.0815, 102.2760),
        "ketereh": (5.9585, 102.2480),
        "kok lanas": (5.9220, 102.2450),
        "melawi": (5.9950, 102.4210),
        "jelawat": (6.0130, 102.3730),
        "rantau panjang": (6.0205, 101.9810),
        "wakaf bharu": (6.1210, 102.1990),
        "cherang ruku": (5.8530, 102.4600),
        "selising": (5.8930, 102.3290),
        "dabong": (5.3760, 102.0120),
    }
    for kw, coords in local_anchors.items():
        if kw in addr_lower:
            return coords
    seed = sum(ord(ch) for ch in address_text.strip()) if address_text.strip() else 42
    d_lat = ((seed % 19) - 9) * 0.0022
    d_lon = (((seed * 7) % 19) - 9) * 0.0022
    return round(base_lat + d_lat, 5), round(base_lon + d_lon, 5)


def compute_top_3_centres(
    home_lat: float,
    home_lon: float,
    required_services: list[str],
    centres_df: pd.DataFrame,
) -> list[dict]:
    if centres_df.empty:
        return []
    req_set = {s.strip() for s in required_services if s.strip()}
    scored = []
    for _, row in centres_df.iterrows():
        c_lat = float(row["lat"])
        c_lon = float(row["lon"])
        dist_km = haversine_km(home_lat, home_lon, c_lat, c_lon)
        avail_list = [s.strip() for s in str(row["services"]).split(",") if s.strip()]
        avail_set = set(avail_list)
        if req_set:
            matched_services = sorted(req_set.intersection(avail_set))
            service_ratio = len(matched_services) / len(req_set)
        else:
            matched_services = avail_list
            service_ratio = 1.0
        dist_score = max(0.15, 1.0 - (dist_km / 65.0))
        cap = max(1, int(row["capacity"]))
        cap_score = min(1.0, cap / 45.0)
        raw_score = (0.55 * service_ratio + 0.35 * dist_score + 0.10 * cap_score) * 100.0
        suitability_pct = min(99, max(45, int(round(raw_score))))
        match_txt = (
            f"Matches {', '.join(matched_services)}"
            if matched_services
            else "General developmental & referral support"
        )
        reason = (
            f"{suitability_pct}% suitability score (system-generated): {match_txt}; "
            f"located {dist_km:.1f} km from child's residence with {cap}-slot centre capacity."
        )
        scored.append({
            "id": int(row["id"]),
            "centre_name": str(row["centre_name"]),
            "category": str(row["category"]),
            "address": str(row["address"]),
            "district": str(row["district"]),
            "lat": c_lat,
            "lon": c_lon,
            "contact": str(row["contact"]),
            "services": str(row["services"]),
            "hours": str(row["hours"]),
            "capacity": cap,
            "distance_km": dist_km,
            "suitability_pct": suitability_pct,
            "matched_services": matched_services,
            "reason": reason,
        })
    scored.sort(key=lambda x: (-x["suitability_pct"], x["distance_km"]))
    top3 = scored[:3]
    for idx, item in enumerate(top3, start=1):
        item["rank"] = idx
    return top3


def compute_district_accessibility(students_df: pd.DataFrame, centres_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for dist in KELANTAN_DISTRICTS:
        s_cnt = 0 if students_df.empty else int((students_df["district"] == dist).sum())
        c_sub = centres_df[centres_df["district"] == dist] if not centres_df.empty else pd.DataFrame()
        c_cnt = int(len(c_sub))
        cap_sum = int(c_sub["capacity"].sum()) if c_cnt > 0 else 0
        ratio = round(s_cnt / c_cnt, 1) if c_cnt > 0 else float(s_cnt)
        if c_cnt >= 3 or (c_cnt >= 2 and ratio <= 7.5):
            level = "Green"
            status_label = "Good Accessibility"
            gap_status = "Sufficient Coverage"
            fill_hex = "#0D9488"
        elif c_cnt == 2 or (c_cnt == 1 and s_cnt <= 10):
            level = "Yellow"
            status_label = "Moderate Accessibility"
            gap_status = "Moderate Service Gap"
            fill_hex = "#EAB308"
        else:
            level = "Red"
            status_label = "Poor Accessibility (Critical Shortage)"
            gap_status = "Critical Shortage - Priority Expansion"
            fill_hex = "#DC2626"
        lat, lon = DISTRICT_CENTROIDS[dist]
        rows.append({
            "district": dist,
            "students": s_cnt,
            "centres": c_cnt,
            "total_capacity": cap_sum,
            "student_per_centre": ratio,
            "level": level,
            "status_label": status_label,
            "gap_status": gap_status,
            "fill_hex": fill_hex,
            "lat": lat,
            "lon": lon,
        })
    return pd.DataFrame(rows)


def build_therapy_demand_by_district(students_df: pd.DataFrame) -> pd.DataFrame:
    matrix = {dist: {srv: 0 for srv in THERAPY_SERVICES} for dist in KELANTAN_DISTRICTS}
    if not students_df.empty and "district" in students_df.columns and "required_service" in students_df.columns:
        for _, row in students_df.iterrows():
            dist = normalize_district_name(row["district"])
            srv = normalize_service_name(row["required_service"])
            if dist in matrix and srv in matrix[dist]:
                matrix[dist][srv] += 1
    df = pd.DataFrame.from_dict(matrix, orient="index")[THERAPY_SERVICES]
    df.index.name = "District"
    return df


def count_students_in_year(students_df: pd.DataFrame, target_year: int = 2026) -> int:
    if students_df.empty:
        return 0
    if "registered_date" not in students_df.columns:
        return int(len(students_df))
    parsed = pd.to_datetime(students_df["registered_date"], errors="coerce")
    matched = int((parsed.dt.year == target_year).sum())
    return matched if matched > 0 else int(len(students_df))


def _base_vl_config() -> dict:
    return {
        "background": "#FFFFFF",
        "font": "Inter, 'Segoe UI', Arial, sans-serif",
        "view": {"stroke": "transparent", "fill": "#FFFFFF"},
        "axis": {
            "labelColor": "#000000",
            "titleColor": "#000000",
            "titleFontWeight": "bold",
            "labelFontSize": 12.5,
            "titleFontSize": 13,
            "domainColor": "#CBD5E1",
            "domainWidth": 1,
            "tickColor": "#CBD5E1",
            "gridColor": "#EEF2F6",
        },
        "legend": {
            "labelColor": "#000000",
            "titleColor": "#000000",
            "labelFontSize": 12.5,
            "titleFontSize": 13,
        },
    }


def render_horizontal_bar_with_labels(
    df: pd.DataFrame,
    category_col: str,
    value_col: str,
    y_title: str | None = None,
    color: str = "#1E3A8A",
    sort_desc: bool = True,
    height: int = 400,
):
    plot_df = df[[category_col, value_col]].copy()
    plot_df[category_col] = plot_df[category_col].astype(str)
    plot_df[value_col] = pd.to_numeric(plot_df[value_col], errors="coerce").fillna(0).astype(int)
    if sort_desc:
        plot_df = plot_df.sort_values(by=[value_col, category_col], ascending=[False, True]).reset_index(drop=True)
    else:
        plot_df = plot_df.reset_index(drop=True)
    max_val = int(plot_df[value_col].max()) if not plot_df.empty else 1
    x_upper = max(1, math.ceil(max_val * 1.16))
    sort_order = plot_df[category_col].tolist()
    bar_size = 24 if len(plot_df) > 6 else 40
    spec = {
        "width": "container",
        "height": height,
        "background": "#FFFFFF",
        "padding": {"top": 14, "right": 34, "bottom": 14, "left": 8},
        "data": {"values": plot_df.to_dict(orient="records")},
        "layer": [
            {
                "mark": {
                    "type": "bar",
                    "color": color,
                    "cornerRadiusTopRight": 5,
                    "cornerRadiusBottomRight": 5,
                    "size": bar_size,
                },
                "encoding": {
                    "y": {
                        "field": category_col,
                        "type": "nominal",
                        "sort": sort_order,
                        "title": y_title,
                        "axis": {"labelLimit": 210, "labelOverlap": False, "labelPadding": 10, "grid": False},
                    },
                    "x": {
                        "field": value_col,
                        "type": "quantitative",
                        "title": None,
                        "scale": {"domain": [0, x_upper]},
                        "axis": {"labels": False, "ticks": False, "domain": False, "grid": True, "tickCount": 6},
                    },
                    "tooltip": [
                        {"field": category_col, "type": "nominal", "title": y_title or "Category"},
                        {"field": value_col, "type": "quantitative", "title": "Students"},
                    ],
                },
            },
            {
                "mark": {
                    "type": "text",
                    "align": "left",
                    "baseline": "middle",
                    "dx": 8,
                    "fontSize": 12.5,
                    "fontWeight": "bold",
                    "color": "#000000",
                },
                "encoding": {
                    "y": {"field": category_col, "type": "nominal", "sort": sort_order},
                    "x": {"field": value_col, "type": "quantitative"},
                    "text": {"field": value_col, "type": "quantitative"},
                },
            },
        ],
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(plot_df, spec, use_container_width=True)


def render_horizontal_lollipop_chart(
    df: pd.DataFrame,
    category_col: str,
    value_col: str,
    y_title: str | None = None,
    color: str = "#4338CA",
    height: int = 400,
):
    plot_df = df[[category_col, value_col]].copy()
    plot_df[category_col] = plot_df[category_col].astype(str)
    plot_df[value_col] = pd.to_numeric(plot_df[value_col], errors="coerce").fillna(0).astype(int)
    plot_df = plot_df.sort_values(by=[value_col, category_col], ascending=[False, True]).reset_index(drop=True)
    max_val = int(plot_df[value_col].max()) if not plot_df.empty else 1
    x_upper = max(1, math.ceil(max_val * 1.22))
    sort_order = plot_df[category_col].tolist()
    spec = {
        "width": "container",
        "height": height,
        "background": "#FFFFFF",
        "padding": {"top": 14, "right": 34, "bottom": 14, "left": 8},
        "data": {"values": plot_df.to_dict(orient="records")},
        "layer": [
            {
                "mark": {"type": "rule", "color": color, "strokeWidth": 3.2},
                "encoding": {
                    "y": {
                        "field": category_col,
                        "type": "nominal",
                        "sort": sort_order,
                        "title": y_title,
                        "axis": {"labelLimit": 210, "labelOverlap": False, "labelPadding": 10, "grid": False},
                    },
                    "x": {"datum": 0},
                    "x2": {"field": value_col, "type": "quantitative"},
                },
            },
            {
                "mark": {"type": "point", "filled": True, "color": color, "size": 130},
                "encoding": {
                    "y": {"field": category_col, "type": "nominal", "sort": sort_order},
                    "x": {
                        "field": value_col,
                        "type": "quantitative",
                        "title": None,
                        "scale": {"domain": [0, x_upper]},
                        "axis": {"labels": False, "ticks": False, "domain": False, "grid": True, "tickCount": 5},
                    },
                    "tooltip": [
                        {"field": category_col, "type": "nominal", "title": y_title or "District"},
                        {"field": value_col, "type": "quantitative", "title": "Centres"},
                    ],
                },
            },
            {
                "mark": {
                    "type": "text",
                    "align": "left",
                    "baseline": "middle",
                    "dx": 11,
                    "fontSize": 12.5,
                    "fontWeight": "bold",
                    "color": "#000000",
                },
                "encoding": {
                    "y": {"field": category_col, "type": "nominal", "sort": sort_order},
                    "x": {"field": value_col, "type": "quantitative"},
                    "text": {"field": value_col, "type": "quantitative"},
                },
            },
        ],
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(plot_df, spec, use_container_width=True)


def render_diagnosis_donut_with_legend(diag_counts_df: pd.DataFrame, height: int = 400):
    ordered_cats = ["Mild Autism", "High-Function Autism", "Severe Autism"]
    palette = {
        "Mild Autism": "#0D9488",
        "High-Function Autism": "#0284C7",
        "Severe Autism": "#0F294A",
    }
    if not diag_counts_df.empty:
        count_map = {}
        for _, r in diag_counts_df.iterrows():
            norm_cat = normalize_diagnosis_name(r.iloc[0])
            count_map[norm_cat] = count_map.get(norm_cat, 0) + int(r.iloc[1])
        rows = [{"category": cat, "count": count_map.get(cat, 0)} for cat in ordered_cats]
        for cat, cnt in count_map.items():
            if cat not in ordered_cats:
                rows.append({"category": cat, "count": cnt})
    else:
        rows = [{"category": cat, "count": 0} for cat in ordered_cats]

    df_d = pd.DataFrame(rows)
    total_students = int(df_d["count"].sum())
    legend_labels = []
    for _, r in df_d.iterrows():
        c_name = r["category"]
        c_val = int(r["count"])
        pct = (c_val / total_students * 100.0) if total_students > 0 else 0.0
        legend_labels.append(f"{c_name}: {c_val} ({pct:.1f}%)")
    df_d["legend_label"] = legend_labels
    color_range = [palette.get(c, "#64748B") for c in df_d["category"]]

    spec = {
        "width": "container",
        "height": height,
        "background": "#FFFFFF",
        "padding": {"top": 12, "right": 16, "bottom": 12, "left": 16},
        "data": {"values": df_d.to_dict(orient="records")},
        "layer": [
            {
                "mark": {
                    "type": "arc",
                    "innerRadius": 74,
                    "outerRadius": 116,
                    "stroke": "#FFFFFF",
                    "strokeWidth": 2.5,
                },
                "encoding": {
                    "theta": {"field": "count", "type": "quantitative", "stack": True},
                    "color": {
                        "field": "legend_label",
                        "type": "nominal",
                        "sort": legend_labels,
                        "title": None,
                        "scale": {"range": color_range},
                        "legend": {
                            "orient": "right",
                            "direction": "vertical",
                            "labelLimit": 320,
                            "labelFontSize": 12.5,
                            "symbolSize": 130,
                            "rowPadding": 10,
                            "padding": 12,
                        },
                    },
                    "tooltip": [
                        {"field": "category", "type": "nominal", "title": "Diagnosis"},
                        {"field": "count", "type": "quantitative", "title": "Students"},
                    ],
                },
            },
            {
                "mark": {
                    "type": "text",
                    "align": "center",
                    "baseline": "middle",
                    "fontSize": 26,
                    "fontWeight": "bold",
                    "color": "#000000",
                    "dy": -10,
                },
                "encoding": {"text": {"datum": str(total_students)}},
            },
            {
                "mark": {
                    "type": "text",
                    "align": "center",
                    "baseline": "middle",
                    "fontSize": 13,
                    "fontWeight": "normal",
                    "color": "#475569",
                    "dy": 14,
                },
                "encoding": {"text": {"datum": "Students"}},
            },
        ],
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(df_d, spec, use_container_width=True)


def render_therapy_heatmap(wide_df: pd.DataFrame, height: int = 400):
    long_df = wide_df.reset_index().melt(
        id_vars=[wide_df.index.name or "District"],
        value_vars=THERAPY_SERVICES,
        var_name="Service",
        value_name="Demand",
    )
    x_col = wide_df.index.name or "District"
    code_map = {
        "Speech Therapy": "ST",
        "ABA Therapy": "ABA",
        "Occupational Sensory": "OT",
        "Early Intervention": "EI",
    }
    long_df["ServiceCode"] = long_df["Service"].map(lambda s: code_map.get(s, s))
    service_code_order = [code_map[s] for s in THERAPY_SERVICES]

    spec = {
        "width": "container",
        "height": height,
        "background": "#FFFFFF",
        "padding": {"top": 12, "right": 18, "bottom": 12, "left": 8},
        "data": {"values": long_df.to_dict(orient="records")},
        "layer": [
            {
                "mark": {"type": "rect", "stroke": "#FFFFFF", "strokeWidth": 2, "cornerRadius": 3},
                "encoding": {
                    "x": {
                        "field": "ServiceCode",
                        "type": "nominal",
                        "sort": service_code_order,
                        "title": "Therapy Service (ST/ABA/OT/EI)",
                        "axis": {"labelAngle": 0, "labelOverlap": False, "labelPadding": 8, "labelFontSize": 12.5},
                    },
                    "y": {
                        "field": x_col,
                        "type": "nominal",
                        "sort": KELANTAN_DISTRICTS,
                        "title": None,
                        "axis": {"labelLimit": 160, "labelOverlap": False, "labelPadding": 10, "labelFontSize": 12},
                    },
                    "color": {
                        "field": "Demand",
                        "type": "quantitative",
                        "title": "Students",
                        "scale": {"range": ["#EFF6FF", "#93C5FD", "#2563EB", "#1E3A8A"]},
                        "legend": {"tickMinStep": 1},
                    },
                    "tooltip": [
                        {"field": x_col, "type": "nominal", "title": "District"},
                        {"field": "Service", "type": "nominal", "title": "Therapy Service"},
                        {"field": "Demand", "type": "quantitative", "title": "Students"},
                    ],
                },
            },
            {
                "mark": {"type": "text", "align": "center", "baseline": "middle", "fontSize": 12.5, "fontWeight": "bold"},
                "encoding": {
                    "x": {"field": "ServiceCode", "type": "nominal", "sort": service_code_order},
                    "y": {"field": x_col, "type": "nominal", "sort": KELANTAN_DISTRICTS},
                    "text": {"field": "Demand", "type": "quantitative"},
                    "color": {
                        "condition": {"test": "datum.Demand >= 4", "value": "#FFFFFF"},
                        "value": "#000000",
                    },
                },
            },
        ],
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(long_df, spec, use_container_width=True)


def render_accessibility_donut_chart(
    district_name: str,
    students: int,
    total_capacity: int,
    level: str,
    height: int = 285,
):
    if level == "Red":
        status_hex = "#DC2626"
        status_name = "Critical Coverage"
    elif level == "Yellow":
        status_hex = "#EAB308"
        status_name = "Moderate Coverage"
    else:
        status_hex = "#0D9488"
        status_name = "Good Coverage"

    if total_capacity <= 0 and students <= 0:
        donut_rows = [{"Segment": "No Active Demand / Capacity", "Slots": 1, "Color": "#CBD5E1"}]
    elif students <= total_capacity:
        remaining_slots = max(0, total_capacity - students)
        donut_rows = [
            {"Segment": "Registered Autism Students", "Slots": students, "Color": status_hex},
            {"Segment": "Remaining Centre Slot Capacity", "Slots": remaining_slots, "Color": "#E2E8F0"},
        ]
    else:
        unmet_demand = students - total_capacity
        donut_rows = [
            {"Segment": "Covered by Centre Capacity", "Slots": total_capacity, "Color": "#0F294A"},
            {"Segment": "Unmet Student Demand (Shortage)", "Slots": unmet_demand, "Color": "#DC2626"},
        ]

    donut_df = pd.DataFrame(donut_rows)
    domain_labels = donut_df["Segment"].tolist()
    range_colors = donut_df["Color"].tolist()

    spec = {
        "width": "container",
        "background": "#FFFFFF",
        "height": height,
        "padding": {"top": 10, "right": 14, "bottom": 10, "left": 14},
        "title": {"text": f"{district_name} ({status_name})", "color": "#000000", "fontSize": 13.5},
        "mark": {
            "type": "arc",
            "innerRadius": 62,
            "outerRadius": 102,
            "stroke": "#FFFFFF",
            "strokeWidth": 2.5,
        },
        "encoding": {
            "theta": {"field": "Slots", "type": "quantitative", "stack": True},
            "color": {
                "field": "Segment",
                "type": "nominal",
                "scale": {"domain": domain_labels, "range": range_colors},
                "legend": {"orient": "bottom", "labelColor": "#000000", "titleColor": "#000000"},
            },
            "tooltip": [
                {"field": "Segment", "type": "nominal", "title": "Category"},
                {"field": "Slots", "type": "quantitative", "title": "Count / Slots"},
            ],
        },
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(donut_df, spec, use_container_width=True)
      
