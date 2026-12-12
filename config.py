"""
Central configuration for the Retail Pricing Intelligence System.
All file paths are relative to the project root so the application runs
portably across local environments and Streamlit Community Cloud.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Data paths
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

PRIMARY_RAW_FILE = RAW_DATA_DIR / "Online Retail.xlsx"
WORKING_RAW_FILE = RAW_DATA_DIR / "Retail_Pricing_Working_Dataset.xlsx"

CLEANED_TRANSACTIONS_PATH = PROCESSED_DATA_DIR / "cleaned_transactions.csv"
PRODUCT_MASTER_PATH = PROCESSED_DATA_DIR / "retail_pricing_master.csv"
DATA_QUALITY_REPORT_PATH = PROCESSED_DATA_DIR / "data_quality_report.csv"

# Database & SQL paths
DB_PATH = BASE_DIR / "retail_pricing.db"
SQL_DIR = BASE_DIR / "sql"
SCHEMA_SQL_PATH = SQL_DIR / "schema.sql"
ANALYSIS_QUERIES_SQL_PATH = SQL_DIR / "analysis_queries.sql"

# Assets paths
ASSETS_DIR = BASE_DIR / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"
STYLES_PATH = ASSETS_DIR / "styles.css"

# Reproducibility & Business Rules
RANDOM_SEED = 42
CURRENCY_SYMBOL = "£"
CURRENCY_CODE = "GBP"

DEFAULT_TARGET_MARGIN_PCT = 30.0
LOW_MARGIN_THRESHOLD_PCT = 15.0
COMPETITOR_TOLERANCE_PCT = 5.0

SCENARIO_MARGINS = {
    "Conservative": 20.0,
    "Balanced": 30.0,
    "Premium": 40.0,
}

# Known non-merchandise stock codes in the UCI Online Retail dataset
NON_MERCHANDISE_CODES = {
    "POST": "Postage charges",
    "DOT": "Dotcom postage",
    "M": "Manual adjustment",
    "D": "Discount",
    "S": "Samples",
    "BANK CHARGES": "Bank charges",
    "C2": "Carriage",
    "AMAZONFEE": "Amazon marketplace fee",
    "CRUK": "CRUK commission",
    "PADS": "Pads to match all cushions (low/zero nominal)",
}

# Transparent keyword-based category mapping (evaluated in order)
CATEGORY_KEYWORDS = {
    "Lighting": [
        "LIGHT", "CANDLE", "LANTERN", "LAMP", "T-LIGHT", "TEALIGHT", "CHANDELIER",
        "TORCH", "NIGHTLIGHT", "NIGHT LIGHT", "SCONCE", "CANDLESTICK",
    ],
    "Home & Kitchen": [
        "MUG", "CUP", "PLATE", "BOWL", "TEAPOT", "KETTLE", "CAKESTAND", "CAKE STAND",
        "CAKE CASE", "TRAY", "JAR", "TIN", "PAN", "SPOON", "FORK", "KNIFE", "CUTLERY",
        "NAPKIN", "TEA TOWEL", "APRON", "OVEN GLOVE", "DOORMAT", "COASTER", "PLACEMAT",
        "BREAD BIN", "KITCHEN", "COOKIE CUTTER", "BAKING", "MIXING", "CHOPSTICK",
        "THERMOMETER", "SCALES", "BOTTLE", "HOT WATER", "FLASK", "TUMBLER", "GLASS",
        "BEAKER", "SAUCER", "DISH", "COLANDER", "JUG", "MUG COSY", "EGG CUP", "LUNCH",
    ],
    "Seasonal Products": [
        "CHRISTMAS", "XMAS", "SANTA", "SNOWMAN", "SNOWMEN", "REINDEER", "ADVENT",
        "BAUBLE", "WREATH", "TREE DECORATION", "GARLAND", "STOCKING", "EASTER",
        "HALLOWEEN", "VALENTINE", "BUNNY", "CHICK", "HOLLY", "NOEL",
    ],
    "Stationery": [
        "NOTEBOOK", "PEN", "PENCIL", "CARD", "STICKER", "TAPE", "ENVELOPE",
        "STATIONERY", "JOURNAL", "SKETCHBOOK", "CHALKBOARD", "CHALK", "RUBBER",
        "ERASER", "CALENDAR", "WRAP", "GIFT TAG", "RIBBON", "SCISSOR", "ORGANISER",
        "BLACKBOARD", "MEMO", "BOOK", "DIARY", "PAPER", "DOILIES", "DOILY",
    ],
    "Toys & Games": [
        "TOY", "GAME", "JIGSAW", "PUZZLE", "DOLL", "TEDDY", "PLAYHOUSE", "SKITTLES",
        "DOMINO", "BINGO", "LUDO", "MARBLE", "SPINNING TOP", "HARMONICA", "GLIDER",
        "BALLOON", "CRAFT", "PAINT SET", "CRAYON", "CLAY", "STENCIL", "SKIPPING ROPE",
        "MONEY BOX", "MONEY BANK", "PIGGY BANK", "SLATE", "PUPPET", "HELICOPTER",
    ],
    "Fashion & Lifestyle": [
        "BAG", "PURSE", "UMBRELLA", "PARASOL", "BRACELET", "NECKLACE", "EARRING",
        "RING", "BROOCH", "HAIR", "MIRROR", "PASSPORT", "LUGGAGE", "WASHBAG",
        "WASH BAG", "COSMETIC", "SLIPPER", "SCARF", "GLOVES", "HAT", "PONCHO",
        "TOWEL", "SPONGE", "BUM BAG", "SHOULDER BAG", "TOTE", "HANDBAG", "CHARM",
        "KEYRING", "KEY RING", "KEY FOB", "HEADPHONES", "ALARM CLOCK", "CLOCK",
    ],
    "Decorative Items": [
        "HEART", "SIGN", "FRAME", "ORNAMENT", "WICKER", "HOOK", "HANGER",
        "HANGING", "DECORATION", "BUNTING", "CABINET", "BOX", "BASKET", "CUSHION",
        "DOORSTOP", "VASE", "TRINKET", "BIRDCAGE", "WALL ART", "PLAQUE", "FLOWER",
        "ROSE", "BUTTERFLY", "BIRD", "STAR", "ANGEL", "MAGNET", "PICTURE",
    ],
    "Gifts & Accessories": [
        "GIFT", "SET OF", "PACK OF", "FELTCRAFT", "VINTAGE", "RETRO", "PARTY",
        "CANDY", "SWEETHEART", "BABUSHKA", "INCENSE", "SOAP", "SEWING", "TRAVEL",
        "COMPACT", "TISSUE", "MATCHES", "STRAW", "HAMMOCK",
    ],
}

# Category-specific simulated cost ratios (Cost_Price / Average_Selling_Price)
# Tuple = (min_ratio, max_ratio) used deterministically per product
CATEGORY_COST_RATIOS = {
    "Home & Kitchen": (0.48, 0.68),
    "Decorative Items": (0.42, 0.64),
    "Gifts & Accessories": (0.45, 0.65),
    "Stationery": (0.35, 0.58),
    "Lighting": (0.46, 0.66),
    "Fashion & Lifestyle": (0.40, 0.62),
    "Toys & Games": (0.44, 0.64),
    "Seasonal Products": (0.38, 0.60),
    "Other / Uncategorized": (0.48, 0.68),
}

SIMULATED_DATA_DISCLAIMER = (
    "Competitor pricing and product cost information in this demonstration is simulated "
    "for analytical purposes. It does not represent verified live market prices or actual "
    "supplier costs."
)

PRICING_ENGINE_WARNING = (
    "This is a rule-based pricing estimate. It does not guarantee maximum sales or profit "
    "because demand elasticity, customer behaviour, inventory constraints, and supplier "
    "conditions are not fully modelled."
)


def get_raw_dataset_path() -> Path:
    """Return the available raw Excel dataset path, preferring Online Retail.xlsx."""
    if PRIMARY_RAW_FILE.exists():
        return PRIMARY_RAW_FILE
    if WORKING_RAW_FILE.exists():
        return WORKING_RAW_FILE
    raise FileNotFoundError(
        f"Dataset not found. Place 'Online Retail.xlsx' or "
        f"'Retail_Pricing_Working_Dataset.xlsx' in {RAW_DATA_DIR}."
    )
