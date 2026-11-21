
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from stories.models import Story


class Command(BaseCommand):
    help = "Export one story and its related content to JSON."

    def add_arguments(self, parser):
        parser.add_argument("story_id", type=int)
        parser.add_argument(
            "--output",
            default="when_i_feel_sad.json",
            help="Output JSON filename",
        )

    def handle(self, *args, **options):
        story_id = options["story_id"]
        output = Path(options["output"])

        try:
            story = Story.objects.get(id=story_id)
        except Story.DoesNotExist:
            raise CommandError(f"Story with ID {story_id} was not found.")

        data = {
            "title": story.title,
            "description": story.description,
            "learning_objectives": story.learning_objectives,
            "estimated_reading_time": story.estimated_reading_time,
            "difficulty": story.difficulty,
            "is_published": story.is_published,
            "cover_image": story.cover_image.name if story.cover_image else "",
            "pages": [],
        }

        for page in story.pages.all():
            page_data = {
                "page_number": page.page_number,
                "illustration": (
                    page.illustration.name if page.illustration else ""
                ),
                "narration_audio": (
                    page.narration_audio.name if page.narration_audio else ""
                ),
                "sentences": [],
            }

            for sentence in page.sentences.all():
                sentence_data = {
                    "sentence_number": sentence.sentence_number,
                    "content": sentence.content,
                    "vocabulary": [],
                }

                for word in sentence.vocabulary_words.all():
                    sentence_data["vocabulary"].append({
                        "word": word.word,
                        "definition": word.definition,
                        "image": word.image.name if word.image else "",
                        "pronunciation_audio": (
                            word.pronunciation_audio.name
                            if word.pronunciation_audio else ""
                        ),
                    })

                page_data["sentences"].append(sentence_data)

            data["pages"].append(page_data)

        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(data, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully exported '{story.title}' to {output}"
            )
        )
