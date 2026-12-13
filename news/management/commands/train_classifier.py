from pathlib import Path

import joblib
import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


class Command(BaseCommand):
    help = "Train the local synthetic-news demo classifier."

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            default="truthly_synthetic_news_demo_dataset.csv",
            help="CSV path, relative to the Django project root",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["csv"])
        if not csv_path.is_absolute():
            csv_path = Path(settings.BASE_DIR) / csv_path
        if not csv_path.exists():
            raise CommandError(f"CSV not found: {csv_path}")

        data = pd.read_csv(csv_path)
        required = {"title", "text", "subject", "label", "is_synthetic", "source_type"}
        missing_columns = sorted(required - set(data.columns))
        if missing_columns:
            raise CommandError(
                "Missing required CSV columns: " + ", ".join(missing_columns)
            )

        missing_values = data[list(required)].isna().sum()
        missing_values = missing_values[missing_values > 0]
        if not missing_values.empty:
            raise CommandError(
                "CSV contains missing values: "
                + ", ".join(f"{column}={count}" for column, count in missing_values.items())
            )

        if data["label"].isin(["REAL", "FAKE"]).sum() != len(data):
            invalid = sorted(set(data["label"].astype(str)) - {"REAL", "FAKE"})
            raise CommandError("Invalid labels found: " + ", ".join(invalid))

        label_counts = data["label"].value_counts()
        if set(label_counts.index) != {"REAL", "FAKE"}:
            raise CommandError("CSV must contain both REAL and FAKE labels.")

        synthetic_values = set(data["is_synthetic"].astype(str).str.strip().str.upper())
        if synthetic_values != {"TRUE"}:
            raise CommandError("All is_synthetic values must be True.")

        duplicate_count = data.duplicated(subset=["title", "text"], keep="first").sum()
        if duplicate_count:
            data = data.drop_duplicates(subset=["title", "text"], keep="first")
            self.stdout.write(
                self.style.WARNING(
                    f"Removed {duplicate_count} duplicate title/text records before splitting."
                )
            )

        data["combined_text"] = (
            data["title"].fillna("").astype(str).str.strip()
            + " "
            + data["subject"].fillna("").astype(str).str.strip()
            + " "
            + data["text"].fillna("").astype(str).str.strip()
        ).str.strip()

        X_train, X_test, y_train, y_test = train_test_split(
            data["combined_text"],
            data["label"],
            test_size=0.2,
            random_state=42,
            stratify=data["label"],
        )

        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
            )),
            ("logistic", LogisticRegression(max_iter=1000, random_state=42)),
        ])
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)

        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test,
            predictions,
            labels=["REAL", "FAKE"],
            average=None,
            zero_division=0,
        )
        metrics = classification_report(
            y_test,
            predictions,
            labels=["REAL", "FAKE"],
            digits=4,
            zero_division=0,
        )

        model_path = Path(settings.BASE_DIR) / "models" / "truthly_news_classifier.joblib"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipeline, model_path)

        self.stdout.write(self.style.SUCCESS(f"Trained demo model saved to {model_path}"))
        self.stdout.write(f"Rows used after duplicate removal: {len(data)}")
        self.stdout.write(
            f"Accuracy: {accuracy_score(y_test, predictions):.4f}"
        )
        self.stdout.write(
            f"REAL - precision: {precision[0]:.4f}, recall: {recall[0]:.4f}, F1: {f1[0]:.4f}"
        )
        self.stdout.write(
            f"FAKE - precision: {precision[1]:.4f}, recall: {recall[1]:.4f}, F1: {f1[1]:.4f}"
        )
        self.stdout.write("Classification report:\n" + metrics)
        self.stdout.write(
            "Confusion matrix (labels REAL, FAKE):\n"
            + str(confusion_matrix(y_test, predictions, labels=["REAL", "FAKE"]))
        )
        self.stdout.write(
            self.style.WARNING(
                "These metrics describe synthetic demo data only, "
                "not real-world factual truth."
            )
        )
