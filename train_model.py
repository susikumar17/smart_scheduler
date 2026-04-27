import pickle
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression

# Training Data
sentences = [
    "I want to book appointment",
    "Book meeting",
    "Schedule appointment",
    "Cancel my appointment",
    "Delete my booking",
    "Reschedule my appointment",
    "Change my timing",
    "Show available slots",
    "What slots are free"
]

labels = [
    "book",
    "book",
    "book",
    "cancel",
    "cancel",
    "reschedule",
    "reschedule",
    "availability",
    "availability"
]

vectorizer = CountVectorizer()
X = vectorizer.fit_transform(sentences)

model = LogisticRegression()
model.fit(X, labels)

pickle.dump(model, open("models/intent_model.pkl", "wb"))
pickle.dump(vectorizer, open("models/vectorizer.pkl", "wb"))

print("Model trained successfully!")
