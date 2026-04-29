import pandas as pd
import random
from faker import Faker
from datetime import datetime, timedelta

fake_en = Faker("en_US")

ARABIC_NAMES = [
    "فاطمة الزهراني", "نورة العتيبي", "هند الشمري", "ريم المطيري",
    "منى الدوسري", "سارة البلوي", "أمل القحطاني", "لينا الحربي",
    "دينا الرشيدي", "وفاء السبيعي", "خلود العنزي", "شيماء الغامدي",
    "رنا الجهني", "مريم الحازمي", "هيفاء السلمي",
]

PRODUCTS = [
    ("Chicco Baby Stroller Trio", "Strollers", 899),
    ("Pampers Premium Diapers Size 3", "Diapers", 129),
    ("Philips Avent Baby Bottle Set", "Feeding", 189),
    ("Fisher-Price Baby Gym Mat", "Toys", 249),
    ("Graco Car Seat Group 0+", "Car Seats", 1299),
    ("Johnson's Baby Wash 500ml", "Bath & Body", 45),
    ("Medela Breast Pump Electric", "Feeding", 799),
    ("LEGO DUPLO Classic Brick Box", "Toys", 199),
    ("Mothercare Sleeping Bag 0-6M", "Bedding", 149),
    ("Pigeon Pacifier Set of 2", "Feeding", 65),
    ("Nuk Baby Audio Monitor", "Safety", 549),
    ("Summer Infant Deluxe Bath Seat", "Bath & Body", 189),
    ("Carter's Newborn Onesie 5-Pack", "Clothing", 129),
    ("Ergobaby Original Carrier", "Carriers", 699),
    ("Skip Hop Forma Diaper Bag", "Bags", 449),
]

CITIES = [
    ("Dubai", "UAE"), ("Abu Dhabi", "UAE"), ("Sharjah", "UAE"),
    ("Riyadh", "KSA"), ("Jeddah", "KSA"), ("Dammam", "KSA"),
    ("Kuwait City", "Kuwait"), ("Muscat", "Oman"),
    ("Doha", "Qatar"), ("Manama", "Bahrain"),
]

STATUSES = ["delivered", "shipped", "processing", "cancelled", "returned", "pending"]
WEIGHTS = [0.45, 0.25, 0.10, 0.08, 0.07, 0.05]


def generate_orders(output_path: str = "data/orders.csv", n: int = 100) -> pd.DataFrame:
    rows = []
    for i in range(n):
        product_name, category, base_price = random.choice(PRODUCTS)
        city, country = random.choice(CITIES)
        order_date = datetime.now() - timedelta(days=random.randint(1, 180))
        rows.append({
            "order_id": f"MZ{10000 + i:05d}",
            "customer_name": random.choice(ARABIC_NAMES),
            "customer_email": fake_en.email(),
            "product_name": product_name,
            "category": category,
            "amount_aed": round(base_price * random.uniform(0.9, 1.2), 2),
            "status": random.choices(STATUSES, weights=WEIGHTS)[0],
            "city": city,
            "country": country,
            "order_date": order_date.strftime("%Y-%m-%d"),
        })
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    df = generate_orders()
    print(f"Generated {len(df)} orders -> data/orders.csv")
