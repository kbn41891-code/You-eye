from hive import referrals

PAGE = ("Invite friends. When your friend signs up with your link, you and your friend both get 500 bonus credits. "
        "Create a free account, no credit card needed.")


def prog(**k):
    return {"name": "Example", "site": "example.com", "terms_url": "https://example.com/referral",
            "quote": "you and your friend both get 500 bonus credits", **k}


def test_confirmed_only_from_the_official_page_itself():
    p = referrals.verify(prog(), fetch=lambda u: PAGE, now=1)
    assert p["status"] == "confirmed" and "free" in p["free_signup"].lower()
    # a sentence the page does not contain (a model invented it) is never confirmed
    assert referrals.verify(prog(quote="you and your friend both get 9000 bonus credits"), fetch=lambda u: PAGE)["status"] == "rejected"
    # a page on another site is never official
    assert referrals.verify(prog(terms_url="https://blog.other.com/example-referral"), fetch=lambda u: PAGE)["status"] == "rejected"
    # a sentence that does not say BOTH people get something is not enough
    assert referrals.verify(prog(quote="Invite friends. When your friend signs up with your link"), fetch=lambda u: PAGE)["status"] == "rejected"


def test_unreachable_page_keeps_waiting_and_vanished_terms_drop_the_program():
    def down(u):
        raise OSError("offline")
    assert referrals.verify(prog(), fetch=down)["status"] == "candidate"
    assert referrals.verify(prog(status="confirmed"), fetch=down)["status"] == "confirmed"
    assert referrals.verify(prog(status="confirmed"), fetch=lambda u: "Referral program ended.")["status"] == "dropped"


def test_discovery_adds_candidates_and_confirms_them_weekly(tmp_path):
    from memory.ledger import Ledger
    led = Ledger(tmp_path / "l.db")
    d = {"programs": [], "discovered": 0}
    ask = lambda prompt: '[{"name": "Example", "site": "www.example.com", "terms_url": "https://example.com/referral", ' \
                         '"quote": "you and your friend both get 500 bonus credits", "bonus": "500 credits each"}]'
    out = referrals.discover(d, ask=ask, search=lambda q, n: [{"title": "t", "url": "u", "snippet": "s"}],
                             fetch=lambda u: PAGE, ledger=led, now=10**9)
    assert out["added"] == ["Example"] and out["confirmed_now"] == ["Example"]
    assert [p["name"] for p in referrals.confirmed(d)] == ["Example"]
    assert "New invite program confirmed: Example" in led.entries("decision")[-1].title
    again = referrals.discover(d, ask=ask, search=lambda q, n: [], fetch=lambda u: PAGE, now=10**9 + 3600)
    assert again["added"] == [] and again["confirmed_now"] == []   # not a week yet, nothing re-added


def test_a_blog_about_a_program_is_not_its_official_page():
    blog = {"name": "PixVerse", "site": "atlascloud.ai", "terms_url": "https://www.atlascloud.ai/blog/guides/pixverse-referral-code",
            "quote": "both you and the person who shared it get bonus credits, on top of the standard signup"}
    assert referrals.verify(blog, fetch=lambda u: blog["quote"])["status"] == "rejected"
    own = {**blog, "site": "pixverse.ai", "terms_url": "https://app.pixverse.ai/referral"}
    assert referrals.verify(own, fetch=lambda u: blog["quote"])["status"] == "confirmed"
    assert referrals.owns("Manus", "manus.im") and referrals.owns("Google One", "google.com")


def test_a_bonus_that_needs_the_friend_to_pay_is_not_free():
    paid = {"name": "ReachSurge", "site": "reachsurge.ai", "terms_url": "https://reachsurge.ai/help/referrals",
            "quote": "Invite friends and both get a one-month account credit after their second successful payment."}
    assert referrals.verify(paid, fetch=lambda u: paid["quote"])["status"] == "rejected"
