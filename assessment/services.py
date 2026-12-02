from django.db import transaction
from django.utils import timezone

from .models import ComprehensionQuestion, AssessmentAnswer, AnswerChoice


@transaction.atomic
def evaluate_assessment(attempt, selected_answers):
    """
    Check the child's answers and calculate the assessment score.

    selected_answers format:
    {
        "1": "3",
        "2": "5",
        "3": "8",
    }
    """

    questions = ComprehensionQuestion.objects.filter(
        story=attempt.story
    )

    score = 0
    total_questions = questions.count()

    for question in questions:
        selected_choice_id = selected_answers.get(
            str(question.id)
        )

        if selected_choice_id is None:
            selected_choice_id = selected_answers.get(question.id)

        selected_choice = None

        if selected_choice_id:
            selected_choice = AnswerChoice.objects.filter(
                id=selected_choice_id,
                question=question
            ).first()

        is_correct = (
            selected_choice is not None
            and selected_choice.is_correct
        )

        if is_correct:
            score += 1

        AssessmentAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={
                'selected_choice': selected_choice,
                'is_correct': is_correct,
            }
        )

    attempt.score = score
    attempt.total_questions = total_questions
    attempt.completed_at = timezone.now()
    attempt.save()

    return attempt


def get_assessment_feedback(score, total_questions):
    """
    Return an encouraging message based on the child's score.
    """

    if total_questions == 0:
        return "Let's try an assessment next time!"

    percentage = (score / total_questions) * 100

    if percentage == 100:
        return "Amazing! You got all the answers right!"

    elif percentage >= 67:
        return "Great job! You're learning so well!"

    elif percentage >= 34:
        return "Good effort! Keep practicing!"

    else:
        return "Don't give up! You can do it!"


from assessment.services import get_assessment_feedback

print(get_assessment_feedback(6, 6))
print(get_assessment_feedback(5, 6))
print(get_assessment_feedback(3, 6))
print(get_assessment_feedback(1, 6))