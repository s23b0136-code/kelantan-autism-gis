import base64
import html
import json
import math
import sqlite3
from datetime import datetime
from io import BytesIO

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="KASIP — Kelantan Autism Service Intelligence Platform",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="collapsed",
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
        "color": "#5B4B8A",
        "accent": "#7C69B3",
        "soft_bg": "#EFEAF9",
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
        "color": "#2E7D6B",
        "accent": "#439A86",
        "soft_bg": "#E3F4EF",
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
        "color": "#2B6CB0",
        "accent": "#4299E1",
        "soft_bg": "#EBF4FF",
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
        "color": "#7C3AED",
        "accent": "#9F67FA",
        "soft_bg": "#F3E8FF",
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

DEFAULT_PUZZLE_BANNER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 280" width="1200" height="280">
  <rect width="1200" height="280" fill="#FFFFFF"/>
  <defs>
    <filter id="sh" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#3D3154" flood-opacity="0.16"/>
    </filter>
    <path id="pz" d="M12,12 H34 C34,5 46,5 46,12 H68 V34 C75,34 75,46 68,46 V68 H46 C46,75 34,75 34,68 H12 V46 C5,46 5,34 12,34 Z"/>
  </defs>
  <g filter="url(#sh)">
    <use href="#pz" x="35" y="18" fill="#EF4444" transform="rotate(-14 70 50)"/>
    <use href="#pz" x="115" y="10" fill="#FACC15" transform="rotate(12 150 45)"/>
    <use href="#pz" x="195" y="24" fill="#3B82F6" transform="rotate(-8 230 58)"/>
    <use href="#pz" x="275" y="8" fill="#10B981" transform="rotate(18 310 42)"/>
    <use href="#pz" x="355" y="22" fill="#A855F7" transform="rotate(-20 390 56)"/>
    <use href="#pz" x="435" y="12" fill="#F97316" transform="rotate(9 470 46)"/>
    <use href="#pz" x="515" y="20" fill="#EC4899" transform="rotate(-12 550 54)"/>
    <use href="#pz" x="595" y="10" fill="#14B8A6" transform="rotate(15 630 44)"/>
    <use href="#pz" x="675" y="24" fill="#FACC15" transform="rotate(-16 710 58)"/>
    <use href="#pz" x="755" y="12" fill="#3B82F6" transform="rotate(10 790 46)"/>
    <use href="#pz" x="835" y="20" fill="#EF4444" transform="rotate(-11 870 54)"/>
    <use href="#pz" x="915" y="10" fill="#84CC16" transform="rotate(14 950 44)"/>
    <use href="#pz" x="995" y="22" fill="#A855F7" transform="rotate(-18 1030 56)"/>
    <use href="#pz" x="1075" y="14" fill="#F97316" transform="rotate(8 1110 48)"/>
    <use href="#pz" x="75" y="74" fill="#22C55E" transform="rotate(22 110 108) scale(0.85)"/>
    <use href="#pz" x="165" y="68" fill="#EC4899" transform="rotate(-15 200 102) scale(0.8)"/>
    <use href="#pz" x="255" y="76" fill="#FACC15" transform="rotate(11 290 110) scale(0.85)"/>
    <use href="#pz" x="395" y="72" fill="#06B6D4" transform="rotate(-24 430 106) scale(0.78)"/>
    <use href="#pz" x="555" y="70" fill="#A855F7" transform="rotate(16 590 104) scale(0.8)"/>
    <use href="#pz" x="725" y="74" fill="#10B981" transform="rotate(-10 760 108) scale(0.82)"/>
    <use href="#pz" x="875" y="68" fill="#F97316" transform="rotate(19 910 102) scale(0.78)"/>
    <use href="#pz" x="965" y="76" fill="#EC4899" transform="rotate(-13 1000 110) scale(0.84)"/>
    <use href="#pz" x="1055" y="72" fill="#3B82F6" transform="rotate(14 1090 106) scale(0.8)"/>
    <use href="#pz" x="135" y="122" fill="#8B5CF6" transform="rotate(-19 170 156) scale(0.72)"/>
    <use href="#pz" x="325" y="118" fill="#EF4444" transform="rotate(15 360 152) scale(0.7)"/>
    <use href="#pz" x="645" y="120" fill="#FACC15" transform="rotate(-14 680 154) scale(0.72)"/>
    <use href="#pz" x="815" y="118" fill="#14B8A6" transform="rotate(21 850 152) scale(0.7)"/>
    <use href="#pz" x="1015" y="124" fill="#F97316" transform="rotate(-16 1050 158) scale(0.72)"/>
  </g>
</svg>"""


def get_banner_data_uri() -> str:
    uploaded = st.session_state.get("custom_banner_bytes")
    mime = st.session_state.get("custom_banner_mime", "image/png")
    if uploaded:
        b64 = base64.b64encode(uploaded).decode("utf-8")
        return f"data:{mime};base64,{b64}"
    b64_svg = base64.b64encode(DEFAULT_PUZZLE_BANNER_SVG.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{b64_svg}"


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
        "Aisyah Humaira",
        "Muhammad Adam",
        "Nurul Izzah",
        "Ahmad Danial",
        "Siti Khadijah",
        "Wan Amirul",
        "Nik Sofea",
        "Che Muhammad Hakim",
        "Tengku Zara",
        "Muhammad Rayyan",
        "Nur Qistina",
        "Ahmad Harith",
        "Putri Damia",
        "Muhammad Iman",
        "Nur Aleesya",
    ]
    dates = [
        "2026-01-15",
        "2026-02-15",
        "2026-03-15",
        "2026-04-15",
        "2026-05-15",
        "2026-06-15",
    ]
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
    cols = [
        "record_id",
        "student_name",
        "age",
        "district",
        "diagnosis",
        "required_service",
        "registered_date",
        "status",
    ]
    if raw_df is None or raw_df.empty:
        return pd.DataFrame(columns=cols)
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
    return df[cols]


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
            fill_hex = "#10B981"
        elif c_cnt == 2 or (c_cnt == 1 and s_cnt <= 10):
            level = "Yellow"
            status_label = "Moderate Accessibility"
            gap_status = "Moderate Service Gap"
            fill_hex = "#F59E0B"
        else:
            level = "Red"
            status_label = "Poor Accessibility (Critical Shortage)"
            gap_status = "Critical Shortage - Priority Expansion"
            fill_hex = "#EF4444"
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
        "font": "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
        "view": {"stroke": "transparent", "fill": "#FFFFFF"},
        "axis": {
            "labelColor": "#3D3154",
            "titleColor": "#3D3154",
            "titleFontWeight": "bold",
            "labelFontSize": 12,
            "titleFontSize": 12.5,
            "domainColor": "#E2DCEB",
            "domainWidth": 1,
            "tickColor": "#E2DCEB",
            "gridColor": "#F3EFFA",
        },
        "legend": {
            "labelColor": "#3D3154",
            "titleColor": "#3D3154",
            "labelFontSize": 12,
            "titleFontSize": 12.5,
        },
    }


def render_horizontal_bar_with_labels(
    df: pd.DataFrame,
    category_col: str,
    value_col: str,
    y_title: str | None = None,
    color: str = "#6D5CAE",
    sort_desc: bool = True,
    height: int = 380,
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
    bar_size = 22 if len(plot_df) > 6 else 36

    spec = {
        "width": "container",
        "height": height,
        "background": "#FFFFFF",
        "padding": {"top": 12, "right": 32, "bottom": 12, "left": 8},
        "data": {"values": plot_df.to_dict(orient="records")},
        "layer": [
            {
                "mark": {
                    "type": "bar",
                    "color": color,
                    "cornerRadiusTopRight": 6,
                    "cornerRadiusBottomRight": 6,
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
                        {"field": value_col, "type": "quantitative", "title": "Count"},
                    ],
                },
            },
            {
                "mark": {
                    "type": "text",
                    "align": "left",
                    "baseline": "middle",
                    "dx": 8,
                    "fontSize": 12,
                    "fontWeight": "bold",
                    "color": "#3D3154",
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
    color: str = "#7C3AED",
    height: int = 380,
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
        "padding": {"top": 12, "right": 32, "bottom": 12, "left": 8},
        "data": {"values": plot_df.to_dict(orient="records")},
        "layer": [
            {
                "mark": {"type": "rule", "color": color, "strokeWidth": 3},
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
                "mark": {"type": "point", "filled": True, "color": color, "size": 125},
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
                    "dx": 10,
                    "fontSize": 12,
                    "fontWeight": "bold",
                    "color": "#3D3154",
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


def render_diagnosis_donut_with_legend(diag_counts_df: pd.DataFrame, height: int = 380):
    ordered_cats = ["Mild Autism", "High-Function Autism", "Severe Autism"]
    palette = {
        "Mild Autism": "#14B8A6",
        "High-Function Autism": "#3B82F6",
        "Severe Autism": "#6D5CAE",
    }
    count_map = {}
    if not diag_counts_df.empty:
        for _, r in diag_counts_df.iterrows():
            norm_cat = normalize_diagnosis_name(r.iloc[0])
            count_map[norm_cat] = count_map.get(norm_cat, 0) + int(r.iloc[1])

    rows = [{"category": cat, "count": count_map.get(cat, 0)} for cat in ordered_cats]
    for cat, cnt in count_map.items():
        if cat not in ordered_cats:
            rows.append({"category": cat, "count": cnt})
    df_d = pd.DataFrame(rows)
    total_students = int(df_d["count"].sum())
    legend_labels = []
    for _, r in df_d.iterrows():
        c_name = r["category"]
        c_val = int(r["count"])
        pct = (c_val / total_students * 100.0) if total_students > 0 else 0.0
        legend_labels.append(f"{c_name}: {c_val} ({pct:.1f}%)")
    df_d["legend_label"] = legend_labels
    color_range = [palette.get(c, "#94A3B8") for c in df_d["category"]]

    spec = {
        "width": "container",
        "height": height,
        "background": "#FFFFFF",
        "padding": {"top": 12, "right": 14, "bottom": 12, "left": 14},
        "data": {"values": df_d.to_dict(orient="records")},
        "layer": [
            {
                "mark": {"type": "arc", "innerRadius": 70, "outerRadius": 110, "stroke": "#FFFFFF", "strokeWidth": 2.5},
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
                            "labelFontSize": 12,
                            "symbolSize": 125,
                            "rowPadding": 10,
                            "padding": 10,
                        },
                    },
                    "tooltip": [
                        {"field": "category", "type": "nominal", "title": "Diagnosis"},
                        {"field": "count", "type": "quantitative", "title": "Students"},
                    ],
                },
            },
            {
                "mark": {"type": "text", "align": "center", "baseline": "middle", "fontSize": 25, "fontWeight": "bold", "color": "#3D3154", "dy": -10},
                "encoding": {"text": {"datum": str(total_students)}},
            },
            {
                "mark": {"type": "text", "align": "center", "baseline": "middle", "fontSize": 12.5, "color": "#6E6287", "dy": 14},
                "encoding": {"text": {"datum": "Students"}},
            },
        ],
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(df_d, spec, use_container_width=True)


def render_therapy_heatmap(wide_df: pd.DataFrame, height: int = 380):
    x_col = wide_df.index.name or "District"
    long_df = wide_df.reset_index().melt(
        id_vars=[x_col],
        value_vars=THERAPY_SERVICES,
        var_name="Service",
        value_name="Demand",
    )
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
        "padding": {"top": 12, "right": 16, "bottom": 12, "left": 8},
        "data": {"values": long_df.to_dict(orient="records")},
        "layer": [
            {
                "mark": {"type": "rect", "stroke": "#FFFFFF", "strokeWidth": 2, "cornerRadius": 4},
                "encoding": {
                    "x": {
                        "field": "ServiceCode",
                        "type": "nominal",
                        "sort": service_code_order,
                        "title": "Therapy Service (ST / ABA / OT / EI)",
                        "axis": {"labelAngle": 0, "labelOverlap": False, "labelPadding": 8, "labelFontSize": 12},
                    },
                    "y": {
                        "field": x_col,
                        "type": "nominal",
                        "sort": KELANTAN_DISTRICTS,
                        "title": None,
                        "axis": {"labelLimit": 150, "labelOverlap": False, "labelPadding": 10, "labelFontSize": 11.5},
                    },
                    "color": {
                        "field": "Demand",
                        "type": "quantitative",
                        "title": "Students",
                        "scale": {"range": ["#F3EFFF", "#C7B8EA", "#8B72CE", "#5B469A"]},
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
                "mark": {"type": "text", "align": "center", "baseline": "middle", "fontSize": 12, "fontWeight": "bold"},
                "encoding": {
                    "x": {"field": "ServiceCode", "type": "nominal", "sort": service_code_order},
                    "y": {"field": x_col, "type": "nominal", "sort": KELANTAN_DISTRICTS},
                    "text": {"field": "Demand", "type": "quantitative"},
                    "color": {
                        "condition": {"test": "datum.Demand >= 6", "value": "#FFFFFF"},
                        "value": "#3D3154",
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
        status_hex = "#EF4444"
        status_name = "Critical Coverage"
    elif level == "Yellow":
        status_hex = "#F59E0B"
        status_name = "Moderate Coverage"
    else:
        status_hex = "#10B981"
        status_name = "Good Coverage"

    if total_capacity <= 0 and students <= 0:
        donut_rows = [{"Segment": "No Active Demand / Capacity", "Slots": 1, "Color": "#CBD5E1"}]
    elif students <= total_capacity:
        remaining_slots = max(0, total_capacity - students)
        donut_rows = [
            {"Segment": "Registered Autism Students", "Slots": students, "Color": status_hex},
            {"Segment": "Remaining Centre Slot Capacity", "Slots": remaining_slots, "Color": "#E9E4F5"},
        ]
    else:
        unmet_demand = students - total_capacity
        donut_rows = [
            {"Segment": "Covered by Centre Capacity", "Slots": total_capacity, "Color": "#5B469A"},
            {"Segment": "Unmet Student Demand (Shortage)", "Slots": unmet_demand, "Color": "#EF4444"},
        ]

    donut_df = pd.DataFrame(donut_rows)
    spec = {
        "width": "container",
        "background": "#FFFFFF",
        "height": height,
        "padding": {"top": 10, "right": 14, "bottom": 10, "left": 14},
        "mark": {"type": "arc", "innerRadius": 60, "outerRadius": 98, "stroke": "#FFFFFF", "strokeWidth": 2.5},
        "encoding": {
            "theta": {"field": "Slots", "type": "quantitative", "stack": True},
            "color": {
                "field": "Segment",
                "type": "nominal",
                "scale": {"domain": donut_df["Segment"].tolist(), "range": donut_df["Color"].tolist()},
                "legend": {"orient": "bottom", "labelColor": "#3D3154", "titleColor": "#3D3154"},
            },
            "tooltip": [
                {"field": "Segment", "type": "nominal", "title": "Category"},
                {"field": "Slots", "type": "quantitative", "title": "Count / Slots"},
            ],
        },
        "title": {"text": f"{district_name} ({status_name})", "color": "#3D3154", "fontSize": 13},
        "config": _base_vl_config(),
    }
    st.vega_lite_chart(donut_df, spec, use_container_width=True)


def render_kelantan_choropleth_map(
    access_df: pd.DataFrame,
    centres_df: pd.DataFrame,
    selected_district: str = "All Districts",
    map_height: int = 500,
):
    geojson_str = json.dumps(KELANTAN_GEOJSON)
    access_map = {row["district"]: row.to_dict() for _, row in access_df.iterrows()}
    access_json = json.dumps(access_map)
    centres_json = json.dumps(centres_df.to_dict(orient="records") if not centres_df.empty else [])
    sel_dist_json = json.dumps(selected_district)

    html_code = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html, body {{
    margin: 0; padding: 0;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #FFFFFF; color: #3D3154;
  }}
  #map {{
    width: 100%; height: {map_height - 54}px;
    border-radius: 16px; border: 1px solid #E5DFF2; background: #F4F1FA;
  }}
  .legend-bar {{
    display: flex; align-items: center; justify-content: space-between;
    flex-wrap: wrap; gap: 10px; padding: 9px 4px 2px 4px;
    font-size: 12px; font-weight: 600; color: #3D3154;
  }}
  .legend-items {{ display: flex; gap: 14px; flex-wrap: wrap; }}
  .lg-item {{ display: flex; align-items: center; gap: 6px; color: #3D3154; }}
  .lg-swatch {{ width: 13px; height: 13px; border-radius: 4px; border: 1px solid rgba(61,49,84,0.22); }}
  .dist-label {{
    background: rgba(255,255,255,0.95); border: 1px solid #C8BEE0;
    border-radius: 8px; padding: 1px 6px; font-size: 10px; font-weight: 700;
    color: #3D3154; white-space: nowrap; text-align: center;
  }}
</style>
</head>
<body>
<div id="map"></div>
<div class="legend-bar">
  <div class="legend-items">
    <div class="lg-item"><span class="lg-swatch" style="background:#10B981;"></span>Good Accessibility</div>
    <div class="lg-item"><span class="lg-swatch" style="background:#F59E0B;"></span>Moderate Accessibility</div>
    <div class="lg-item"><span class="lg-swatch" style="background:#EF4444;"></span>Poor Accessibility</div>
    <div class="lg-item"><span class="lg-swatch" style="background:#6D5CAE;border-radius:999px;"></span>Autism Centre</div>
  </div>
  <div style="color:#6E6287;">Kelantan State (10 Districts)</div>
</div>
<script>
const kelantanGeo = {geojson_str};
const accessData = {access_json};
const centres = {centres_json};
const selectedDist = {sel_dist_json};

const kelantanBounds = L.latLngBounds([4.50, 101.40], [6.32, 102.62]);
const map = L.map('map', {{
  maxBounds: kelantanBounds,
  maxBoundsViscosity: 0.9,
  minZoom: 8,
  maxZoom: 16
}});

L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
  attribution: '&copy; OpenStreetMap contributors'
}}).addTo(map);

let targetLayer = null;
const geoLayer = L.geoJSON(kelantanGeo, {{
  style: function(feature) {{
    const dName = feature.properties.district;
    const info = accessData[dName] || {{ fill_hex: "#94A3B8" }};
    const isSelected = (selectedDist !== "All Districts" && dName === selectedDist);
    return {{
      fillColor: info.fill_hex,
      weight: isSelected ? 3.5 : 1.6,
      opacity: 1,
      color: isSelected ? "#3D3154" : "#FFFFFF",
      fillOpacity: isSelected ? 0.62 : 0.44
    }};
  }},
  onEachFeature: function(feature, layer) {{
    const dName = feature.properties.district;
    const info = accessData[dName] || {{}};
    if (selectedDist !== "All Districts" && dName === selectedDist) {{
      targetLayer = layer;
    }}
    layer.bindPopup(
      `<div style="font-family:Inter,sans-serif;min-width:210px;line-height:1.45;color:#3D3154;">` +
      `<div style="font-size:14px;font-weight:800;border-bottom:1px solid #E5DFF2;padding-bottom:4px;margin-bottom:6px;">${{dName}} District</div>` +
      `<div><strong>Accessibility:</strong> ${{info.status_label || "N/A"}}</div>` +
      `<div><strong>Registered Students:</strong> ${{info.students ?? 0}}</div>` +
      `<div><strong>Available Centres:</strong> ${{info.centres ?? 0}}</div>` +
      `<div><strong>Total Slot Capacity:</strong> ${{info.total_capacity ?? 0}}</div>` +
      `<div><strong>Student-to-Centre Ratio:</strong> ${{info.student_per_centre ?? 0}}:1</div>` +
      `</div>`
    );
    const center = layer.getBounds().getCenter();
    L.marker(center, {{
      interactive: false,
      icon: L.divIcon({{
        className: "",
        html: `<div class="dist-label">${{dName}} (${{info.students ?? 0}}s / ${{info.centres ?? 0}}c)</div>`,
        iconSize: [125, 20],
        iconAnchor: [62, 10]
      }})
    }}).addTo(map);
  }}
}}).addTo(map);

if (targetLayer) {{
  map.fitBounds(targetLayer.getBounds(), {{ padding: [35, 35] }});
}} else {{
  map.fitBounds(geoLayer.getBounds(), {{ padding: [15, 15] }});
}}

centres.forEach(c => {{
  if (selectedDist !== "All Districts" && c.district !== selectedDist) return;
  const markerIcon = L.divIcon({{
    className: "",
    html: `<div style="width:24px;height:24px;border-radius:999px;background:#6D5CAE;border:2.5px solid #FFFFFF;color:#FFFFFF;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;box-shadow:0 2px 6px rgba(61,49,84,0.25);">C</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12]
  }});
  const m = L.marker([c.lat, c.lon], {{ icon: markerIcon }}).addTo(map);
  m.bindPopup(
    `<div style="font-family:Inter,sans-serif;min-width:230px;line-height:1.45;color:#3D3154;">` +
    `<div style="font-size:13.5px;font-weight:800;margin-bottom:4px;">${{c.centre_name}}</div>` +
    `<div style="font-size:11.5px;font-weight:700;color:#6D5CAE;margin-bottom:6px;">${{c.category}} - ${{c.district}}</div>` +
    `<div style="font-size:12px;"><strong>Address:</strong> ${{c.address}}</div>` +
    `<div style="font-size:12px;"><strong>Services:</strong> ${{c.services}}</div>` +
    `<div style="font-size:12px;"><strong>Hours:</strong> ${{c.hours}}</div>` +
    `<div style="font-size:12px;"><strong>Contact:</strong> ${{c.contact}} | <strong>Capacity:</strong> ${{c.capacity}}</div>` +
    `</div>`
  );
}});
</script>
</body>
</html>"""
    components.html(html_code, height=map_height, scrolling=False)


def render_recommendation_gis_map(
    access_df: pd.DataFrame,
    rec_ctx: dict,
    map_height: int = 490,
):
    geojson_str = json.dumps(KELANTAN_GEOJSON)
    access_map = {row["district"]: row.to_dict() for _, row in access_df.iterrows()}
    access_json = json.dumps(access_map)
    ctx_json = json.dumps(rec_ctx)

    html_code = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html, body {{
    margin: 0; padding: 0;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #FFFFFF; color: #3D3154;
  }}
  #recMap {{
    width: 100%; height: {map_height - 52}px;
    border-radius: 16px; border: 1px solid #E5DFF2; background: #F4F1FA;
  }}
  @keyframes dashFlow {{
    to {{ stroke-dashoffset: -36; }}
  }}
  .house-pin {{
    width: 34px; height: 34px; border-radius: 999px;
    background: #3D3154; border: 3px solid #FFFFFF;
    color: #FFFFFF; font-size: 13px; font-weight: 800;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 3px 8px rgba(61,49,84,0.3);
  }}
  .num-pin {{
    width: 34px; height: 34px; border-radius: 999px;
    border: 3px solid #FFFFFF; color: #FFFFFF;
    font-size: 14px; font-weight: 800;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 3px 8px rgba(61,49,84,0.25);
  }}
  .num-pin.active-focus {{
    transform: scale(1.2);
    border: 3.5px solid #FACC15;
  }}
  .animated-route {{
    animation: dashFlow 1.2s linear infinite;
  }}
  .legend-strip {{
    display: flex; justify-content: space-between; align-items: center;
    flex-wrap: wrap; gap: 10px; padding: 8px 4px 2px 4px;
    font-size: 12px; font-weight: 600; color: #3D3154;
  }}
</style>
</head>
<body>
<div id="recMap"></div>
<div class="legend-strip">
  <div style="display:flex;gap:14px;flex-wrap:wrap;color:#3D3154;">
    <span><strong>H = Child's Home</strong></span>
    <span><span style="display:inline-block;width:11px;height:11px;border-radius:999px;background:#10B981;vertical-align:middle;"></span> <strong>#1 Best</strong></span>
    <span><span style="display:inline-block;width:11px;height:11px;border-radius:999px;background:#3B82F6;vertical-align:middle;"></span> <strong>#2 Second</strong></span>
    <span><span style="display:inline-block;width:11px;height:11px;border-radius:999px;background:#7C3AED;vertical-align:middle;"></span> <strong>#3 Third</strong></span>
  </div>
  <div style="color:#6E6287;">KASIP GIS Matcher</div>
</div>
<script>
const kelantanGeo = {geojson_str};
const accessData = {access_json};
const ctx = {ctx_json};

const kelantanBounds = L.latLngBounds([4.50, 101.40], [6.32, 102.62]);
const map = L.map('recMap', {{
  maxBounds: kelantanBounds,
  maxBoundsViscosity: 0.9,
  minZoom: 8,
  maxZoom: 16
}});

L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
  attribution: '&copy; OpenStreetMap contributors'
}}).addTo(map);

L.geoJSON(kelantanGeo, {{
  style: function(feature) {{
    const dName = feature.properties.district;
    const info = accessData[dName] || {{ fill_hex: "#94A3B8" }};
    const isHomeDist = (dName === ctx.district);
    return {{
      fillColor: info.fill_hex,
      weight: isHomeDist ? 2.5 : 1.2,
      opacity: 1,
      color: isHomeDist ? "#3D3154" : "#FFFFFF",
      fillOpacity: isHomeDist ? 0.28 : 0.14
    }};
  }}
}}).addTo(map);

const homeLatLng = [ctx.home_lat, ctx.home_lon];
const houseIcon = L.divIcon({{
  className: "",
  html: `<div class="house-pin" title="Child Residential Location">H</div>`,
  iconSize: [34, 34],
  iconAnchor: [17, 17]
}});
const homeMarker = L.marker(homeLatLng, {{ icon: houseIcon, zIndexOffset: 1000 }}).addTo(map);
homeMarker.bindPopup(
  `<div style="font-family:Inter,sans-serif;min-width:210px;line-height:1.45;color:#3D3154;">` +
  `<div style="font-size:13.5px;font-weight:800;">Child's Residential Location</div>` +
  `<div style="font-size:12.5px;font-weight:700;margin:3px 0;">${{ctx.child_name}} (Age ${{ctx.age}})</div>` +
  `<div style="font-size:12px;"><strong>District:</strong> ${{ctx.district}}</div>` +
  `<div style="font-size:12px;"><strong>Address:</strong> ${{ctx.residential_address}}</div>` +
  `<div style="font-size:12px;"><strong>Required:</strong> ${{(ctx.required_services || []).join(", ")}}</div>` +
  `</div>`
);

const rankColors = {{ 1: "#10B981", 2: "#3B82F6", 3: "#7C3AED" }};
const allPoints = [homeLatLng];
const centreMarkers = {{}};

(ctx.top3 || []).forEach(c => {{
  const cLatLng = [c.lat, c.lon];
  allPoints.push(cLatLng);
  const col = rankColors[c.rank] || "#10B981";
  const isFocused = (ctx.focused_rank === c.rank);

  L.polyline([homeLatLng, cLatLng], {{
    color: col,
    weight: isFocused ? 4.2 : 2.8,
    opacity: isFocused ? 0.95 : 0.78,
    dashArray: "10, 8",
    className: "animated-route"
  }}).addTo(map);

  const midLat = (homeLatLng[0] + cLatLng[0]) / 2;
  const midLon = (homeLatLng[1] + cLatLng[1]) / 2;
  L.marker([midLat, midLon], {{
    interactive: false,
    icon: L.divIcon({{
      className: "",
      html: `<div style="background:#FFFFFF;border:1.5px solid ${{col}};color:#3D3154;border-radius:999px;padding:1px 7px;font-size:10.5px;font-weight:800;white-space:nowrap;">#${{c.rank}}: ${{c.distance_km}} km</div>`,
      iconSize: [82, 20],
      iconAnchor: [41, 10]
    }})
  }}).addTo(map);

  const focusClass = isFocused ? "active-focus" : "";
  const numIcon = L.divIcon({{
    className: "",
    html: `<div class="num-pin ${{focusClass}}" style="background:${{col}};">${{c.rank}}</div>`,
    iconSize: [34, 34],
    iconAnchor: [17, 17]
  }});
  const m = L.marker(cLatLng, {{ icon: numIcon, zIndexOffset: 900 - c.rank }}).addTo(map);
  m.bindPopup(
    `<div style="font-family:Inter,sans-serif;min-width:235px;line-height:1.45;color:#3D3154;">` +
    `<div style="display:inline-block;background:${{col}};color:#FFFFFF;font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;margin-bottom:5px;">#${{c.rank}} - ${{c.suitability_pct}}% Suitability</div>` +
    `<div style="font-size:14px;font-weight:800;">${{c.centre_name}}</div>` +
    `<div style="font-size:12px;font-weight:700;margin:3px 0;">Distance from Home: ${{c.distance_km}} km</div>` +
    `<div style="font-size:12px;"><strong>Address:</strong> ${{c.address}}</div>` +
    `<div style="font-size:12px;"><strong>Services:</strong> ${{c.services}}</div>` +
    `<div style="font-size:12px;"><strong>Hours:</strong> ${{c.hours}}</div>` +
    `<div style="font-size:12px;"><strong>Contact:</strong> ${{c.contact}}</div>` +
    `</div>`
  );
  centreMarkers[c.rank] = m;
}});

if (ctx.focused_rank && centreMarkers[ctx.focused_rank]) {{
  const targetC = ctx.top3.find(x => x.rank === ctx.focused_rank);
  map.setView(homeLatLng, 11);
  setTimeout(() => {{
    map.flyTo([targetC.lat, targetC.lon], 14, {{ animate: true, duration: 1.2 }});
    setTimeout(() => {{ centreMarkers[ctx.focused_rank].openPopup(); }}, 1250);
  }}, 350);
}} else {{
  const groupBounds = L.latLngBounds(allPoints);
  map.fitBounds(groupBounds, {{ padding: [48, 48], maxZoom: 13 }});
  setTimeout(() => {{ homeMarker.openPopup(); }}, 450);
}}
</script>
</body>
</html>"""
    components.html(html_code, height=map_height, scrolling=False)


# ---------------------------------------------------------------------------
# Session State Defaults
# ---------------------------------------------------------------------------
if "active_portal" not in st.session_state:
    st.session_state["active_portal"] = "Admin"
if "admin_subpage" not in st.session_state:
    st.session_state["admin_subpage"] = "Executive Analytics"
if "parent_subpage" not in st.session_state:
    st.session_state["parent_subpage"] = "Parent Overview"
if "analytics_selected_district" not in st.session_state:
    st.session_state["analytics_selected_district"] = "Kota Bharu"
if "open_flipbook_key" not in st.session_state:
    st.session_state["open_flipbook_key"] = None
if "custom_banner_bytes" not in st.session_state:
    st.session_state["custom_banner_bytes"] = None
if "custom_banner_mime" not in st.session_state:
    st.session_state["custom_banner_mime"] = "image/png"

for m in MODULES_4:
    pk = f"fb_page_{m['key']}"
    if pk not in st.session_state:
        st.session_state[pk] = 0

if "latest_recommendation_context" not in st.session_state:
    init_centres = load_centres_df()
    def_lat, def_lon = 6.1180, 102.2480
    def_top3 = compute_top_3_centres(def_lat, def_lon, ["Speech Therapy", "Occupational Sensory"], init_centres)
    st.session_state["latest_recommendation_context"] = {
        "reg_code": "REG-PREVIEW",
        "child_name": "Aisyah Humaira",
        "age": 6,
        "diagnosis": "Mild Autism",
        "residential_address": "Jalan Sultan Yahya Petra, 15150 Kota Bharu, Kelantan",
        "district": "Kota Bharu",
        "home_lat": def_lat,
        "home_lon": def_lon,
        "required_services": ["Speech Therapy", "Occupational Sensory"],
        "parent_name": "Noraini binti Ismail",
        "parent_contact": "012-987 6543",
        "top3": def_top3,
        "focused_rank": 0,
        "selected_centre": def_top3[0]["centre_name"] if def_top3 else "",
        "just_submitted": False,
    }


# ---------------------------------------------------------------------------
# KASIP Soft Pastel Lavender Card Styling
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

      html, body, .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        background-color: #F3F0FA !important;
        color: #3D3154 !important;
      }

      header[data-testid="stHeader"] {
        background: transparent !important;
        height: 0px !important;
      }

      .block-container {
        max-width: 1120px !important;
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
        margin: 0 auto !important;
      }

      /* Centered rounded KASIP card container */
      .kasip-shell {
        background: #FAF8FE;
        border: 1px solid #E7E1F5;
        border-radius: 32px;
        padding: 28px 34px 36px 34px;
        box-shadow: 0 14px 40px rgba(61, 49, 84, 0.06);
      }

      /* 1. Puzzle Banner */
      .kasip-banner-box {
        width: 100%;
        height: 220px;
        background: #FFFFFF;
        border: 1px solid #EBE5F7;
        border-radius: 22px;
        overflow: hidden;
        margin-bottom: 24px;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.8);
      }
      .kasip-banner-box img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: top center;
        display: block;
      }

      /* 2. Header Row */
      .kasip-header-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        flex-wrap: wrap;
        margin-bottom: 22px;
      }
      .kasip-brand-left {
        display: flex;
        align-items: center;
        gap: 14px;
      }
      .kasip-icon-square {
        width: 48px;
        height: 48px;
        background: #FFFFFF;
        border: 1px solid #E6E0F4;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 12px rgba(61, 49, 84, 0.05);
        flex-shrink: 0;
      }
      .kasip-title {
        font-size: 28px;
        font-weight: 800;
        color: #3D3154;
        line-height: 1.1;
        letter-spacing: -0.02em;
      }
      .kasip-subtitle-caps {
        font-size: 11px;
        font-weight: 700;
        color: #776B91;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-top: 4px;
      }
      .kasip-pill-badge {
        background: #E4F7EE;
        color: #16794C;
        border: 1px solid #BCE9D4;
        border-radius: 999px;
        padding: 6px 14px;
        font-size: 12.5px;
        font-weight: 700;
        white-space: nowrap;
      }

      /* 3. Hero Section */
      .kasip-hero-heading {
        font-size: clamp(32px, 4vw, 44px);
        font-weight: 800;
        color: #3D3154;
        line-height: 1.15;
        letter-spacing: -0.025em;
        margin: 0 0 8px 0;
      }
      .kasip-hero-sub {
        font-size: 16px;
        font-weight: 400;
        color: #6E6287;
        margin: 0 0 16px 0;
      }
      .kasip-dots-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 26px;
      }
      .kasip-dots {
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .kasip-dot {
        width: 11px;
        height: 11px;
        border-radius: 999px;
        display: inline-block;
      }

      /* 4. Navigation Section */
      .kasip-nav-label {
        font-size: 11.5px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #7E7299;
        margin-bottom: 10px;
      }

      /* Style primary & secondary buttons as clean pastel nav tiles */
      div[data-testid="stHorizontalBlock"] .stButton > button {
        border-radius: 16px !important;
        padding: 16px 18px !important;
        min-height: 78px !important;
        font-weight: 700 !important;
        font-size: 15px !important;
        transition: all 0.16s ease !important;
        box-shadow: 0 2px 8px rgba(61, 49, 84, 0.03) !important;
      }
      div[data-testid="stHorizontalBlock"] .stButton > button[kind="primary"] {
        background-color: #EAE3FA !important;
        color: #3D3154 !important;
        border: 1.5px solid #7C5CFA !important;
      }
      div[data-testid="stHorizontalBlock"] .stButton > button[kind="secondary"] {
        background-color: #FFFFFF !important;
        color: #3D3154 !important;
        border: 1px solid #E4DEF2 !important;
      }
      div[data-testid="stHorizontalBlock"] .stButton > button:hover {
        transform: translateY(-1px);
        border-color: #7C5CFA !important;
      }

      /* Content cards & panels */
      .kasip-panel {
        background: #FFFFFF;
        border: 1px solid #E8E2F5;
        border-radius: 20px;
        padding: 20px 22px;
        margin-bottom: 16px;
      }
      .kasip-kpi {
        background: #FFFFFF;
        border: 1px solid #E8E2F5;
        border-radius: 18px;
        padding: 16px 18px;
      }
      .kasip-kpi-lbl {
        font-size: 11.5px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #776B91;
        margin-bottom: 6px;
      }
      .kasip-kpi-val {
        font-size: 28px;
        font-weight: 800;
        color: #3D3154;
        line-height: 1.1;
      }
      .kasip-kpi-sub {
        font-size: 12px;
        color: #6E6287;
        margin-top: 5px;
        font-weight: 500;
      }
      .status-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11.5px;
        font-weight: 700;
      }
      .st-approved { background: #E4F7EE; color: #16794C; border: 1px solid #BCE9D4; }
      .st-pending { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
      .st-rejected { background: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }

      @media (max-width: 768px) {
        .kasip-shell {
          padding: 18px 16px 24px 16px;
          border-radius: 22px;
        }
        .kasip-banner-box {
          height: 155px;
          border-radius: 16px;
        }
        .kasip-title {
          font-size: 23px;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Top Centered Card Shell: Banner -> Header -> Hero -> 2-Tab Navigation
# ---------------------------------------------------------------------------
banner_uri = get_banner_data_uri()

st.markdown('<div class="kasip-shell">', unsafe_allow_html=True)

# 1. Banner
st.markdown(
    f"""
    <div class="kasip-banner-box">
        <img src="{banner_uri}" alt="KASIP Puzzle Banner" />
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("Update Banner Image (Optional)", expanded=False):
    up_img = st.file_uploader("Upload puzzle banner image", type=["png", "jpg", "jpeg", "webp"], key="banner_uploader")
    if up_img is not None:
        st.session_state["custom_banner_bytes"] = up_img.getvalue()
        st.session_state["custom_banner_mime"] = up_img.type or "image/png"
    if st.session_state.get("custom_banner_bytes") and st.button("Reset to Default Puzzle Banner", key="reset_banner_btn"):
        st.session_state["custom_banner_bytes"] = None
        st.rerun()

# 2. Header Row
st.markdown(
    """
    <div class="kasip-header-row">
        <div class="kasip-brand-left">
            <div class="kasip-icon-square">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#5B4B8A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M19.43 12.06c.35-.35.57-.83.57-1.36 0-1.1-.9-2-2-2-.53 0-1.01.22-1.36.57l-.64.64V6a2 2 0 0 0-2-2h-4.05l.64-.64c.35-.35.57-.83.57-1.36 0-1.1-.9-2-2-2-.53 0-1.01.22-1.36.57L6.35 4H5a2 2 0 0 0-2 2v1.35l-.64.64C2.01 8.34 1.79 8.82 1.79 9.35c0 1.1.9 2 2 2 .53 0 1.01-.22 1.36-.57L5.79 10.14v4.05l-.64.64c-.35.35-.57.83-.57 1.36 0 1.1.9 2 2 2 .53 0 1.01-.22 1.36-.57l.64-.64H13a2 2 0 0 0 2-2v-1.35l.64-.64z"/>
                </svg>
            </div>
            <div>
                <div class="kasip-title">KASIP</div>
                <div class="kasip-subtitle-caps">KELANTAN AUTISM SERVICE INTELLIGENCE PLATFORM</div>
            </div>
        </div>
        <div class="kasip-pill-badge">FYP Prototype</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 3. Hero Section
st.markdown(
    """
    <h1 class="kasip-hero-heading">Every Piece Matters</h1>
    <p class="kasip-hero-sub">Connecting families, services and communities across Kelantan.</p>
    <div class="kasip-dots-row">
        <div class="kasip-dots">
            <span class="kasip-dot" style="background:#FACC15;"></span>
            <span class="kasip-dot" style="background:#F472B6;"></span>
            <span class="kasip-dot" style="background:#14B8A6;"></span>
            <span class="kasip-dot" style="background:#3B82F6;"></span>
            <span class="kasip-dot" style="background:#8B5CF6;"></span>
        </div>
        <div title="Neurodiversity & Continuous Care" style="display:flex;align-items:center;">
            <svg width="26" height="14" viewBox="0 0 32 16" fill="none" stroke="#7C3AED" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
                <path d="M10.5 13C6.9 13 4 10.3 4 7s2.9-6 6.5-6c3.8 0 6.2 4.4 9 7.8 2.8 3.4 5.2 4.2 8 4.2 3.1 0 5.5-2.7 5.5-6s-2.4-6-5.5-6c-2.8 0-5.2.8-8 4.2-2.8 3.4-5.2 6.8-9 6.8z"/>
            </svg>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 4. Navigation Section (2 equal-width buttons in one row)
st.markdown('<div class="kasip-nav-label">DASHBOARD NAVIGATION</div>', unsafe_allow_html=True)

nav_col1, nav_col2 = st.columns(2, gap="medium")
is_admin = st.session_state["active_portal"] == "Admin"

with nav_col1:
    if st.button(
        "⊞  Admin",
        key="portal_btn_admin",
        type="primary" if is_admin else "secondary",
        use_container_width=True,
    ):
        st.session_state["active_portal"] = "Admin"
        st.rerun()

with nav_col2:
    if st.button(
        "👥  Parent Portal",
        key="portal_btn_parent",
        type="primary" if not is_admin else "secondary",
        use_container_width=True,
    ):
        st.session_state["active_portal"] = "Parent Portal"
        st.rerun()

st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Load Data for Active Portal
# ---------------------------------------------------------------------------
students_df = load_students_df()
centres_df = load_centres_df()
regs_df = load_registrations_df()
access_df = compute_district_accessibility(students_df, centres_df)
therapy_dist_df = build_therapy_demand_by_district(students_df)

# ---------------------------------------------------------------------------
# 5. Content Area
# ---------------------------------------------------------------------------
if st.session_state["active_portal"] == "Admin":
    admin_tabs = [
        "Executive Analytics",
        "Student Registry",
        "Registration Approvals",
        "GIS Accessibility Map",
        "Centre Management",
        "District Drill-Down",
    ]
    selected_admin_tab = st.radio(
        "Admin Sections",
        options=admin_tabs,
        index=admin_tabs.index(st.session_state["admin_subpage"])
        if st.session_state["admin_subpage"] in admin_tabs
        else 0,
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state["admin_subpage"] = selected_admin_tab
    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    if selected_admin_tab == "Executive Analytics":
        total_students = int(len(students_df))
        verified_students = int((students_df["status"] == "Verified Active").sum()) if not students_df.empty else 0
        total_centres = int(len(centres_df))
        cap_total = int(centres_df["capacity"].sum()) if not centres_df.empty else 0
        districts_covered = int((access_df["centres"] > 0).sum()) if not access_df.empty else 0

        k1, k2, k3, k4 = st.columns(4, gap="small")
        k1.markdown(
            f'<div class="kasip-kpi"><div class="kasip-kpi-lbl">Registered Students</div><div class="kasip-kpi-val">{total_students}</div><div class="kasip-kpi-sub">Active in SQLite Registry</div></div>',
            unsafe_allow_html=True,
        )
        k2.markdown(
            f'<div class="kasip-kpi"><div class="kasip-kpi-lbl">Verified Records</div><div class="kasip-kpi-val">{verified_students}</div><div class="kasip-kpi-sub">{round((verified_students / max(1, total_students)) * 100, 1)}% Verification Rate</div></div>',
            unsafe_allow_html=True,
        )
        k3.markdown(
            f'<div class="kasip-kpi"><div class="kasip-kpi-lbl">Autism Centres</div><div class="kasip-kpi-val">{total_centres}</div><div class="kasip-kpi-sub">Total Capacity: {cap_total} Slots</div></div>',
            unsafe_allow_html=True,
        )
        k4.markdown(
            f'<div class="kasip-kpi"><div class="kasip-kpi-lbl">Districts Covered</div><div class="kasip-kpi-val">{districts_covered} / 10</div><div class="kasip-kpi-sub">Kelantan State Districts</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

        r1_c1, r1_c2 = st.columns(2, gap="medium")
        with r1_c1:
            st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 4px 0;">Students by District</h4><p style="color:#6E6287;font-size:13px;margin:0 0 10px 0;">Registered autism students across Kelantan (highest to lowest).</p>', unsafe_allow_html=True)
            render_horizontal_bar_with_labels(access_df[["district", "students"]], "district", "students", color="#6D5CAE", height=360)
            st.markdown("</div>", unsafe_allow_html=True)

        with r1_c2:
            st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 4px 0;">Diagnosis Distribution</h4><p style="color:#6E6287;font-size:13px;margin:0 0 10px 0;">Breakdown of registered students by diagnosis category.</p>', unsafe_allow_html=True)
            diag_counts = students_df["diagnosis"].value_counts().reset_index() if not students_df.empty else pd.DataFrame(columns=["diagnosis", "count"])
            render_diagnosis_donut_with_legend(diag_counts, height=360)
            st.markdown("</div>", unsafe_allow_html=True)

        r2_c1, r2_c2 = st.columns(2, gap="medium")
        with r2_c1:
            st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 4px 0;">Required Therapy Services</h4><p style="color:#6E6287;font-size:13px;margin:0 0 10px 0;">Student demand across required therapy service types.</p>', unsafe_allow_html=True)
            serv_series = students_df["required_service"].value_counts() if not students_df.empty else pd.Series(dtype=int)
            serv_df = pd.DataFrame({"Therapy Service": THERAPY_SERVICES})
            serv_df["Students"] = serv_df["Therapy Service"].map(lambda s: int(serv_series.get(s, 0)))
            render_horizontal_bar_with_labels(serv_df, "Therapy Service", "Students", color="#14B8A6", height=360)
            st.markdown("</div>", unsafe_allow_html=True)

        with r2_c2:
            st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 4px 0;">Autism Centres by District</h4><p style="color:#6E6287;font-size:13px;margin:0 0 10px 0;">Active autism service centres per district.</p>', unsafe_allow_html=True)
            render_horizontal_lollipop_chart(access_df[["district", "centres"]], "district", "centres", color="#7C3AED", height=360)
            st.markdown("</div>", unsafe_allow_html=True)

        r3_c1, r3_c2 = st.columns(2, gap="medium")
        with r3_c1:
            st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 4px 0;">Therapy Demand by District</h4><p style="color:#6E6287;font-size:13px;margin:0 0 10px 0;">ST: Speech | ABA: ABA | OT: Occupational Sensory | EI: Early Intervention</p>', unsafe_allow_html=True)
            render_therapy_heatmap(therapy_dist_df, height=360)
            st.markdown("</div>", unsafe_allow_html=True)

        with r3_c2:
            students_2026 = count_students_in_year(students_df, 2026)
            st.markdown(
                f"""
                <div class="kasip-panel" style="height:444px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;">
                    <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:#776B91;">2026 REGISTRATION SUMMARY</div>
                    <div style="font-size:64px;font-weight:800;color:#5B4B8A;line-height:1.05;margin:10px 0;">{students_2026}</div>
                    <div style="font-size:15px;font-weight:600;color:#6E6287;">students registered in 2026</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    elif selected_admin_tab == "Student Registry":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 12px 0;">Student Registry Management</h4>', unsafe_allow_html=True)
        f1, f2, f3 = st.columns([2, 1.2, 1.2])
        search_q = f1.text_input("Search by Name or Record ID", placeholder="e.g., KOD-1000 or Aisyah")
        dist_filter = f2.selectbox("District", ["All Districts"] + KELANTAN_DISTRICTS)
        diag_filter = f3.selectbox("Diagnosis", ["All Categories"] + DIAGNOSIS_CATEGORIES)

        filtered_df = students_df.copy()
        if search_q.strip():
            q = search_q.strip().lower()
            filtered_df = filtered_df[
                filtered_df["student_name"].str.lower().str.contains(q, na=False)
                | filtered_df["record_id"].str.lower().str.contains(q, na=False)
            ]
        if dist_filter != "All Districts":
            filtered_df = filtered_df[filtered_df["district"] == dist_filter]
        if diag_filter != "All Categories":
            filtered_df = filtered_df[filtered_df["diagnosis"] == diag_filter]

        st.dataframe(filtered_df, use_container_width=True, hide_index=True)

        with st.form("add_student_form", clear_on_submit=True):
            st.markdown("**Add New Student Record**")
            a1, a2, a3, a4 = st.columns(4)
            new_rid = a1.text_input("Record ID", value=f"KOD-{1000 + len(students_df)}")
            new_sname = a2.text_input("Student Full Name")
            new_sage = a3.number_input("Age", min_value=1, max_value=21, value=6)
            new_sdist = a4.selectbox("District", KELANTAN_DISTRICTS)
            a5, a6, a7, a8 = st.columns(4)
            new_sdiag = a5.selectbox("Diagnosis", DIAGNOSIS_CATEGORIES)
            new_sserv = a6.selectbox("Required Therapy", THERAPY_SERVICES)
            new_sdate = a7.text_input("Registered Date", value=datetime.now().strftime("%Y-%m-%d"))
            new_sstat = a8.selectbox("Status", ["Verified Active", "Pending Verification"])
            if st.form_submit_button("Save Student Record", type="primary"):
                if new_rid.strip() and new_sname.strip():
                    conn = get_conn()
                    try:
                        conn.execute(
                            """
                            INSERT INTO students (record_id, student_name, age, district, diagnosis, required_service, registered_date, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (new_rid.strip(), new_sname.strip(), int(new_sage), new_sdist, new_sdiag, new_sserv, new_sdate.strip(), new_sstat),
                        )
                        conn.commit()
                        st.success(f"Added {new_rid.strip()}.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Record ID already exists.")
                    finally:
                        conn.close()
                else:
                    st.error("Record ID and Student Name are required.")
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_admin_tab == "Registration Approvals":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 12px 0;">Parent Registration Submissions</h4>', unsafe_allow_html=True)
        if regs_df.empty:
            st.info("No parent registrations found.")
        else:
            for _, r in regs_df.iterrows():
                badge_cls = "st-approved" if r["status"] == "Approved" else ("st-rejected" if r["status"] == "Rejected" else "st-pending")
                with st.container(border=True):
                    c_l, c_r = st.columns([3.2, 1], vertical_alignment="center")
                    with c_l:
                        st.markdown(
                            f"**{html.escape(str(r['reg_code']))} — {html.escape(str(r['child_name']))}** "
                            f"(Age {r['age']} · {html.escape(str(r['diagnosis']))}) "
                            f"<span class='status-pill {badge_cls}'>{html.escape(str(r['status']))}</span>",
                            unsafe_allow_html=True,
                        )
                        st.caption(
                            f"District: {r['district']} | Services: {r['required_services']} | "
                            f"Preferred Centre: {r['selected_centre'] or 'None'} | Parent: {r['parent_name']} ({r['parent_contact']})"
                        )
                    with c_r:
                        if st.button("Approve", key=f"app_{r['id']}", type="primary", use_container_width=True):
                            conn = get_conn()
                            conn.execute("UPDATE parent_registrations SET status='Approved' WHERE id=?", (int(r["id"]),))
                            conn.commit()
                            conn.close()
                            st.rerun()
                        if st.button("Reject", key=f"rej_{r['id']}", type="secondary", use_container_width=True):
                            conn = get_conn()
                            conn.execute("UPDATE parent_registrations SET status='Rejected' WHERE id=?", (int(r["id"]),))
                            conn.commit()
                            conn.close()
                            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_admin_tab == "GIS Accessibility Map":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 8px 0;">Kelantan District GIS Accessibility Choropleth Map</h4>', unsafe_allow_html=True)
        sel_map_dist = st.selectbox("Zoom to District", ["All Districts"] + KELANTAN_DISTRICTS)
        render_kelantan_choropleth_map(access_df, centres_df, selected_district=sel_map_dist, map_height=490)
        st.dataframe(
            access_df[["district", "students", "centres", "total_capacity", "student_per_centre", "status_label"]],
            use_container_width=True,
            hide_index=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_admin_tab == "Centre Management":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 10px 0;">Autism Service Centres in Kelantan</h4>', unsafe_allow_html=True)
        st.dataframe(
            centres_df[["id", "centre_name", "category", "district", "services", "hours", "capacity", "contact"]],
            use_container_width=True,
            hide_index=True,
        )
        with st.form("add_centre_form", clear_on_submit=True):
            st.markdown("**Add New Autism Centre**")
            c1, c2, c3 = st.columns(3)
            cname = c1.text_input("Centre Name")
            ccat = c2.selectbox("Category", ["Community-Based Rehabilitation (PDK)", "Government Hospital Rehab", "Government Health Clinic Rehab", "NGO Special Education & Therapy", "Private Therapy Clinic"])
            cdist = c3.selectbox("District", KELANTAN_DISTRICTS)
            c4, c5, c6 = st.columns([2, 1, 1])
            caddr = c4.text_input("Address")
            clat = c5.number_input("Latitude", min_value=4.50, max_value=6.30, value=6.1200, format="%.5f")
            clon = c6.number_input("Longitude", min_value=101.40, max_value=102.60, value=102.2400, format="%.5f")
            c7, c8, c9 = st.columns([1.2, 1.8, 1])
            ccontact = c7.text_input("Contact", value="+609-744 0000")
            cservs = c8.multiselect("Services", THERAPY_SERVICES, default=["Speech Therapy", "Early Intervention"])
            ccap = c9.number_input("Capacity Slots", min_value=1, max_value=500, value=25)
            if st.form_submit_button("Add Centre", type="primary"):
                if cname.strip() and caddr.strip() and cservs:
                    conn = get_conn()
                    conn.execute(
                        """
                        INSERT INTO autism_centres (centre_name, category, address, district, lat, lon, contact, services, hours, capacity)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (cname.strip(), ccat, caddr.strip(), cdist, float(clat), float(clon), ccontact.strip(), ", ".join(cservs), "Sun-Thu: 8:30 AM - 4:30 PM", int(ccap)),
                    )
                    conn.commit()
                    conn.close()
                    st.success("Centre added.")
                    st.rerun()
                else:
                    st.error("Please fill in centre name, address, and at least one service.")
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_admin_tab == "District Drill-Down":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 10px 0;">District Accessibility & Capacity Drill-Down</h4>', unsafe_allow_html=True)
        chosen_dist = st.selectbox("Select District", KELANTAN_DISTRICTS, index=KELANTAN_DISTRICTS.index(st.session_state["analytics_selected_district"]))
        st.session_state["analytics_selected_district"] = chosen_dist
        d_row = access_df[access_df["district"] == chosen_dist].iloc[0]

        dc1, dc2 = st.columns([1.1, 1.3], gap="medium")
        with dc1:
            render_accessibility_donut_chart(chosen_dist, int(d_row["students"]), int(d_row["total_capacity"]), str(d_row["level"]), height=280)
        with dc2:
            st.markdown(f"### {chosen_dist}")
            st.write(f"**Status:** {d_row['status_label']} ({d_row['gap_status']})")
            st.write(f"**Registered Students:** {d_row['students']} | **Centres:** {d_row['centres']} | **Total Capacity:** {d_row['total_capacity']} slots")
            st.write(f"**Student-to-Centre Ratio:** {d_row['student_per_centre']}:1")

        st.dataframe(
            access_df[["district", "students", "centres", "total_capacity", "student_per_centre", "status_label", "gap_status"]],
            use_container_width=True,
            hide_index=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

else:
    # Parent Portal
    parent_tabs = ["Parent Overview", "Child Registration", "GIS Centre Matcher", "Learning Modules"]
    selected_parent_tab = st.radio(
        "Parent Portal Sections",
        options=parent_tabs,
        index=parent_tabs.index(st.session_state["parent_subpage"])
        if st.session_state["parent_subpage"] in parent_tabs
        else 0,
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state["parent_subpage"] = selected_parent_tab
    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    if selected_parent_tab == "Parent Overview":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 6px 0;">Parents & Guardian Support Portal</h4><p style="color:#6E6287;font-size:13.5px;margin:0 0 14px 0;">Register your child, discover nearby autism centres on the Kelantan GIS map, track approval status, and use home learning guides.</p>', unsafe_allow_html=True)
        if regs_df.empty:
            st.info("No registrations submitted yet.")
        else:
            st.dataframe(
                regs_df[["reg_code", "child_name", "district", "required_services", "selected_centre", "status", "submitted_at"]],
                use_container_width=True,
                hide_index=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_parent_tab == "Child Registration":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 12px 0;">Child Registration & Automatic GIS Centre Matching</h4>', unsafe_allow_html=True)
        with st.form("parent_reg_form"):
            c1, c2, c3 = st.columns([1.6, 0.8, 1.2])
            child_name = c1.text_input("Child's Full Name *", placeholder="e.g., Aisyah Humaira binti Ahmad")
            child_age = c2.number_input("Child's Age *", min_value=1, max_value=21, value=6)
            diagnosis_cat = c3.selectbox("Diagnosis Category *", DIAGNOSIS_CATEGORIES)

            c4, c5 = st.columns([2, 1])
            res_address = c4.text_input("Residential Address in Kelantan *", placeholder="e.g., Lot 45, Jalan Kubang Kerian, 16150 Kota Bharu, Kelantan")
            district_in = c5.selectbox("District in Kelantan *", KELANTAN_DISTRICTS)

            req_services = st.multiselect("Required Therapy Services *", THERAPY_SERVICES, default=["Speech Therapy", "Occupational Sensory"])

            p1, p2 = st.columns(2)
            parent_name = p1.text_input("Parent / Guardian Name *", placeholder="e.g., Ahmad bin Ismail")
            parent_contact = p2.text_input("Contact Number *", placeholder="e.g., 012-987 6543")

            if st.form_submit_button("Submit and Find Suitable Centres", type="primary", use_container_width=True):
                if not child_name.strip() or not res_address.strip() or not req_services or not parent_name.strip() or len(parent_contact.strip()) < 8:
                    st.error("Please complete all required fields and enter a valid contact number.")
                else:
                    home_lat, home_lon = estimate_home_coordinates(district_in, res_address)
                    top3 = compute_top_3_centres(home_lat, home_lon, req_services, centres_df)
                    conn = get_conn()
                    cur = conn.cursor()
                    cur.execute("SELECT COUNT(*) FROM parent_registrations")
                    reg_code = f"REG-2026-{cur.fetchone()[0] + 1:03d}"
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                    cur.execute(
                        """
                        INSERT INTO parent_registrations
                        (reg_code, child_name, age, diagnosis, residential_address, district, home_lat, home_lon,
                         required_services, parent_name, parent_contact, recommended_centres_json,
                         selected_centre, status, submitted_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
                        """,
                        (
                            reg_code, child_name.strip(), int(child_age), diagnosis_cat,
                            res_address.strip(), district_in, home_lat, home_lon,
                            ", ".join(req_services), parent_name.strip(), parent_contact.strip(),
                            json.dumps(top3), top3[0]["centre_name"] if top3 else "", now_str,
                        ),
                    )
                    conn.commit()
                    conn.close()
                    st.session_state["latest_recommendation_context"] = {
                        "reg_code": reg_code,
                        "child_name": child_name.strip(),
                        "age": int(child_age),
                        "diagnosis": diagnosis_cat,
                        "residential_address": res_address.strip(),
                        "district": district_in,
                        "home_lat": home_lat,
                        "home_lon": home_lon,
                        "required_services": req_services,
                        "parent_name": parent_name.strip(),
                        "parent_contact": parent_contact.strip(),
                        "top3": top3,
                        "focused_rank": 0,
                        "selected_centre": top3[0]["centre_name"] if top3 else "",
                        "just_submitted": True,
                    }
                    st.session_state["parent_subpage"] = "GIS Centre Matcher"
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_parent_tab == "GIS Centre Matcher":
        rec_ctx = st.session_state["latest_recommendation_context"]
        live_top3 = compute_top_3_centres(rec_ctx["home_lat"], rec_ctx["home_lon"], rec_ctx["required_services"], centres_df)
        rec_ctx["top3"] = live_top3

        st.markdown('<div class="kasip-panel">', unsafe_allow_html=True)
        st.markdown(f"**Matched for:** {html.escape(rec_ctx['child_name'])} ({html.escape(rec_ctx['district'])}) · **ID:** `{rec_ctx['reg_code']}`")

        m_col, c_col = st.columns([1.35, 1], gap="medium")
        with m_col:
            if st.button("Reset Map Overview", key="reset_rec_map"):
                rec_ctx["focused_rank"] = 0
                st.rerun()
            render_recommendation_gis_map(access_df, rec_ctx, map_height=480)
        with c_col:
            rank_cols = {1: "#10B981", 2: "#3B82F6", 3: "#7C3AED"}
            for c in live_top3:
                with st.container(border=True):
                    st.markdown(
                        f"<span style='background:{rank_cols.get(c['rank'], '#10B981')};color:#fff;padding:2px 9px;border-radius:999px;font-size:11px;font-weight:700;'>"
                        f"#{c['rank']} · {c['suitability_pct']}% Match ({c['distance_km']} km)</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**{html.escape(c['centre_name'])}**")
                    st.caption(f"{c['address']} | {c['services']}")
                    st.caption(c["reason"])
                    if st.button("Focus Route on Map", key=f"focus_r_{c['rank']}", use_container_width=True):
                        rec_ctx["focused_rank"] = c["rank"]
                        st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    elif selected_parent_tab == "Learning Modules":
        st.markdown('<div class="kasip-panel"><h4 style="margin:0 0 12px 0;">Parents Learning Flipbook Modules</h4>', unsafe_allow_html=True)
        open_key = st.session_state["open_flipbook_key"]
        if open_key is None:
            m_cols = st.columns(2, gap="medium")
            for idx, mod in enumerate(MODULES_4):
                with m_cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(
                            f"""
                            <div style="background:linear-gradient(135deg,{mod['color']},{mod['accent']});color:#FFFFFF;border-radius:14px;padding:18px;margin-bottom:10px;">
                                <div style="font-size:11px;font-weight:700;letter-spacing:0.06em;opacity:0.9;">{html.escape(mod['code'])} · {html.escape(mod['domain'])}</div>
                                <div style="font-size:18px;font-weight:800;margin:6px 0;">{html.escape(mod['title'])}</div>
                                <div style="font-size:12.5px;opacity:0.95;">{html.escape(mod['cover_desc'])}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        if st.button(f"Open {mod['title']}", key=f"open_fb_{mod['key']}", type="primary", use_container_width=True):
                            st.session_state["open_flipbook_key"] = mod["key"]
                            st.session_state[f"fb_page_{mod['key']}"] = 0
                            st.rerun()
        else:
            mod = next(m for m in MODULES_4 if m["key"] == open_key)
            p_key = f"fb_page_{mod['key']}"
            cur_p = st.session_state[p_key]
            total_p = len(mod["pages"]) + 1

            if st.button("← Back to All 4 Modules"):
                st.session_state["open_flipbook_key"] = None
                st.rerun()

            if cur_p == 0:
                p_title = f"Cover — {mod['title']}"
                p_sub = mod["domain"]
                p_body = mod["cover_desc"]
                p_steps = "- Use 'Next Page' below to step through practical daily guidance."
            else:
                p_title, p_body, p_steps = mod["pages"][cur_p - 1]
                p_sub = f"{mod['code']} · {mod['title']}"

            steps_html = "<br>".join(html.escape(line) for line in p_steps.split("\n"))
            st.markdown(
                f"""
                <div style="background:#FAF8FE;border:1px solid #E5DFF2;border-left:6px solid {mod['color']};border-radius:16px;padding:22px;margin:10px 0;">
                    <div style="font-size:12px;font-weight:700;color:#6E6287;margin-bottom:6px;">{html.escape(p_sub)} — Page {cur_p + 1} of {total_p}</div>
                    <h4 style="margin:0 0 8px 0;">{html.escape(p_title)}</h4>
                    <p style="margin:0 0 12px 0;">{html.escape(p_body)}</p>
                    <div style="background:#FFFFFF;border:1px solid #ECE7F7;border-radius:12px;padding:14px;line-height:1.65;font-size:13.5px;">{steps_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b_prev, b_mid, b_next = st.columns([1, 1.5, 1])
            if b_prev.button("Previous Page", disabled=(cur_p == 0), use_container_width=True):
                st.session_state[p_key] = cur_p - 1
                st.rerun()
            b_mid.markdown(f"<div style='text-align:center;padding-top:8px;font-weight:700;'>Page {cur_p + 1} / {total_p}</div>", unsafe_allow_html=True)
            if b_next.button("Next Page", disabled=(cur_p >= total_p - 1), type="primary", use_container_width=True):
                st.session_state[p_key] = cur_p + 1
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)
