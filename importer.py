"""Bank statement importer and auto-categorizer."""
import re

KEYWORDS = {
    "Food": ["swiggy", "zomato", "dominos", "mess", "cafe", "restaurant",
             "kfc", "mcdonalds", "canteen", "bakery"],
    "Transport": ["uber", "ola", "rapido", "pmpml", "metro", "irctc",
                  "petrol", "redbus"],
    "Shopping": ["amazon", "flipkart", "myntra", "meesho", "ajio",
                 "bigbasket", "dmart", "blinkit"],
    "Bills": ["jio", "airtel", "bsnl", "electricity", "rent", "recharge",
              "broadband"],
    "Entertainment": ["netflix", "spotify", "bookmyshow", "hotstar", "pvr"],
    "Health": ["pharmacy", "apollo", "medical", "hospital", "clinic"],
    "Education": ["udemy", "stationery", "xerox", "college", "books",
                  "coursera"],
}


def categorize(description):
    """Return the category for a description, or 'Other'."""
    text = str(description).lower()
    for category, words in KEYWORDS.items():
        for word in words:
            # \b matches whole words, so "ola" does not match "cola"
            if re.search(rf"\b{word}\b", text):
                return category
    return "Other"