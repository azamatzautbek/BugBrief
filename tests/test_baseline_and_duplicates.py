from app.analyzers.baseline import BaselineAnalyzer
from app.duplicates import find_duplicates, tokenize

A = BaselineAnalyzer()


def test_vague_report_misses_most_fields():
    rep = A.analyze("login doesnt work on the site, pls fix asap")
    for f in ["steps_to_reproduce", "expected_result", "environment", "frequency", "error_details"]:
        assert f in rep.missing_info
    assert len(rep.follow_up_questions) == len(rep.missing_info)


def test_complete_report_has_few_missing():
    text = ("1. Open /register\n2. Enter used email\n3. Press Sign up\nExpected: error message. "
            "Actual: page reloads. Firefox 133 on Ubuntu. Always. Console: \"TypeError: x is undefined\"")
    rep = A.analyze(text)
    assert rep.missing_info == []
    assert rep.steps_to_reproduce == ["Open /register", "Enter used email", "Press Sign up"]


def test_severity_rules():
    assert A.analyze("After delete all tasks are deleted, data loss").severity == "critical"
    assert A.analyze("the app crashes when I rotate the phone").severity == "high"
    assert A.analyze("Typo on the home page title text").severity == "low"


def test_tokenize_removes_stopwords():
    assert tokenize("The Save button is broken") == ["save", "broken"]


def test_duplicates_found_and_sorted():
    existing = [(1, "Save gives 500", "clicking save on course edit page shows 500 error"),
                (2, "Typo", "typo on home page")]
    found = find_duplicates("course save returns a 500 error", existing, threshold=0.2)
    assert found and found[0][0] == 1


def test_no_duplicates_on_empty_store():
    assert find_duplicates("anything", [], 0.3) == []
