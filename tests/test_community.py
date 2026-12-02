from types import SimpleNamespace

from eval.community import inspect_community


def test_review_reads_closed_threads_and_comment_bodies():
    class Api:
        def get_repo_discussions(self, *args, **kwargs):
            return [SimpleNamespace(num=1, title="Data question", status="closed", is_pull_request=False)]

        def get_discussion_details(self, *args, **kwargs):
            return SimpleNamespace(events=[SimpleNamespace(content="Argilla re-rating changes labels")])

    result = inspect_community("owner/data", Api())
    assert result["complete"]
    assert "Argilla" in result["discussions"][0]["review_terms"]


def test_unavailable_review_is_not_an_empty_review():
    class Api:
        def get_repo_discussions(self, *args, **kwargs):
            raise OSError("unavailable")

    result = inspect_community("owner/data", Api())
    assert not result["complete"] and result["error"] == "OSError"
