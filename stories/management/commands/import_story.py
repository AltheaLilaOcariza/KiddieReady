
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.contrib.auth import get_user_model

from stories.models import Story, StoryPage, StorySentence, VocabularyWord


class Command(BaseCommand):
    help = "Import a story from a JSON export."

    def add_arguments(self, parser):
        parser.add_argument("json_file", type=str)
        parser.add_argument(
            "--created-by",
            required=True,
            help="Username of the account that will own the story.",
        )

    def handle(self, *args, **options):
        json_path = Path(options["json_file"])
        username = options["created_by"]

        if not json_path.is_file():
            raise CommandError(f"File not found: {json_path}")

        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as error:
            raise CommandError(f"Could not read JSON file: {error}")

        User = get_user_model()
        user = User.objects.filter(username=username).first()

        if user is None:
            raise CommandError(
                f"User '{username}' does not exist. "
                "Please check the username."
            )

        if Story.objects.filter(title=data["title"]).exists():
            raise CommandError(
                f"A story named '{data['title']}' already exists."
            )

        try:
            with transaction.atomic():
                story = Story.objects.create(
                    created_by=user,
                    title=data["title"],
                    description=data["description"],
                    learning_objectives=data["learning_objectives"],
                    estimated_reading_time=data["estimated_reading_time"],
                    difficulty=data["difficulty"],
                    is_published=data["is_published"],
                    cover_image=data["cover_image"],
                )

                for page_data in data["pages"]:
                    page = StoryPage.objects.create(
                        story=story,
                        page_number=page_data["page_number"],
                        illustration=page_data["illustration"],
                        narration_audio=page_data["narration_audio"],
                    )

                    for sentence_data in page_data["sentences"]:
                        sentence = StorySentence.objects.create(
                            page=page,
                            sentence_number=sentence_data["sentence_number"],
                            content=sentence_data["content"],
                        )

                        for word_data in sentence_data["vocabulary"]:
                            word, _ = VocabularyWord.objects.get_or_create(
                                word=word_data["word"],
                                defaults={
                                    "definition": word_data["definition"],
                                    "image": word_data["image"],
                                    "pronunciation_audio": word_data[
                                        "pronunciation_audio"
                                    ],
                                },
                            )

                            sentence.vocabulary_words.add(word)

        except Exception as error:
            raise CommandError(f"Import failed: {error}")

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully imported '{story.title}'."
            )
        )
