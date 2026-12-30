"""테스트에 쓰는 가상의 자기소개서와 AI 응답."""

from app.schemas import AnalysisResult, Answer

ANSWERS = [Answer(question="협업 경험을 작성해 주세요.", text="저는 매일 회의를 제안했습니다.")]

_check = {"level": "보통", "comment": "팀 규모와 역할이 빠져 있습니다."}

RESULT = AnalysisResult.model_validate(
    {
        "answers": [
            {
                "sentence_fixes": [
                    {
                        "kind": "표현",
                        "original": "저는 매일 회의를 제안했습니다.",
                        "revised": "저는 매일 10분 회의를 열자고 제안했습니다.",
                        "reason": "제안한 내용이 분명해집니다.",
                    }
                ],
                "competencies": [
                    {
                        "name": "협업 능력",
                        "evidence": ["저는 매일 회의를 제안했습니다."],
                        "comment": "소통을 주도한 점이 드러납니다.",
                    }
                ],
                "keywords": ["협업"],
                "specificity": _check,
                "problem_solving": _check,
                "support": _check,
                "question_fit": _check,
                "repetitions": [],
                "improvements": [
                    {
                        "problem": "성과가 없습니다.",
                        "recommendation": "결과를 추가하세요.",
                        "example": "그 결과 [수치]를 달성했습니다.",
                    }
                ],
            }
        ],
        "overall": {
            "summary": "행동이 드러납니다.",
            "strengths": ["주도성"],
            "weaknesses": ["성과"],
        },
    }
)
