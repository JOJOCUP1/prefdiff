import pytest

from eval.review_trl_edits import edit_shape


@pytest.mark.parametrize("old,fixed,shape", [
    ("A sentence.", '"A sentence."', "outer_quotes_added"),
    ("A, B.", "A, B", "terminal_period_changed"),
    ('I said, "Go?"', '"I said, \'Go?\'"', "quotation_marks_changed"),
    ("1. A\n2. B", "Here is the list of the requested items:\n1. A\n2. B", "prefatory_line_added"),
    ("A is true.", "A is not true.", "wording_or_content_rewrite"),
    ("A, B.", "B, A.", "wording_or_content_rewrite"),
])
def test_review_describes_literal_edits_without_equating_changed_words(old, fixed, shape):
    assert edit_shape(old, fixed) == shape
