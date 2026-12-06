import html
import json
import re
from typing import Any

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.tests.factories import UserFactory

from .content import FAQ_ITEMS
from .models import WaitlistEntry


def _json_ld_payloads(response: Any) -> list[dict[str, Any]]:
    body = response.content.decode()
    return [
        json.loads(match)
        for match in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            body,
            flags=re.DOTALL,
        )
    ]


class HomeViewTests(TestCase):
    def test_home_page_renders(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "pages/home.html")
        self.assertTemplateUsed(response, "pages/base_landing.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "Ti Kloud")

    def test_landing_page_includes_core_sections(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, "Deploy web apps from Git")
        for anchor in ("features", "how-it-works", "pricing", "faq", "waitlist"):
            self.assertContains(response, f'id="{anchor}"')

    def test_landing_page_loads_its_assets(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, "css/landing.css")
        self.assertContains(response, "js/landing.js")

    def test_theme_control_is_available(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, "data-theme-choice")
        self.assertContains(response, "data-theme-menu")
        for choice in ("light", "dark", "system"):
            self.assertContains(response, f'value="{choice}"')
        self.assertContains(response, "tikloud-theme")

    def test_anonymous_visitor_is_invited_to_sign_in(self) -> None:
        response = self.client.get(reverse("pages:home"))

        login_url = reverse("accounts:login")
        self.assertContains(response, "Sign in")
        self.assertContains(response, f'href="{login_url}"')

    def test_authenticated_visitor_sees_dashboard(self) -> None:
        self.client.force_login(UserFactory.create())

        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, f'href="{reverse("accounts:profile")}"')
        self.assertContains(response, f'action="{reverse("accounts:logout")}"')
        self.assertContains(response, "Sign out")

    def test_faq_questions_are_visible(self) -> None:
        response = self.client.get(reverse("pages:home"))
        body = html.unescape(response.content.decode())

        for item in FAQ_ITEMS:
            self.assertIn(str(item.question), body)
            self.assertIn(str(item.answer), body)

    def test_no_fabricated_social_proof_or_metrics(self) -> None:
        response = self.client.get(reverse("pages:home"))

        for invented in (
            "Acme Cloud",
            "Northwind",
            "Globex",
            "Initech",
            "Helios",
            "Umbra",
            "Jordan M.",
            "Priya S.",
            "Marco R.",
            "99.99%",
            "38ms",
            "14 regions",
            "12k",
            "8.4s",
            "$20",
            "All systems operational",
            "sales@tikloud.example",
            "hello@tikloud.example",
            "privacy@tikloud.example",
            "legal@tikloud.example",
        ):
            self.assertNotContains(response, invented)


class HomeMetadataTests(TestCase):
    def test_title_and_description(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(
            response,
            "<title>Ti Kloud — Open-source PaaS for Git deployments</title>",
        )
        self.assertContains(
            response,
            "Deploy web apps from Git with Ti Kloud, an open-source PaaS.",
        )

    def test_canonical_open_graph_and_twitter(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, 'href="https://tikloud.test/"')
        self.assertContains(response, 'property="og:url" content="https://tikloud.test/"')
        self.assertContains(
            response,
            'property="og:image" content="https://tikloud.test/static/og/ti-kloud.png"',
        )
        self.assertContains(response, 'name="twitter:card" content="summary_large_image"')
        self.assertContains(response, 'property="og:site_name" content="Ti Kloud"')
        self.assertContains(response, 'property="og:locale" content="en_US"')
        self.assertContains(response, 'property="og:locale:alternate" content="fr_FR"')

    @override_settings(SITE_URL="https://staging.tikloud.test")
    def test_canonical_follows_site_url(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, 'href="https://staging.tikloud.test/"')

    def test_exactly_one_h1(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertEqual(response.content.decode().count("<h1"), 1)

    def test_structured_data_is_valid_and_matches_visible_faq(self) -> None:
        response = self.client.get(reverse("pages:home"))
        payloads = _json_ld_payloads(response)

        self.assertEqual(len(payloads), 1)
        graph = payloads[0]["@graph"]
        types = {item["@type"] for item in graph}
        self.assertEqual(
            types,
            {"Organization", "WebSite", "SoftwareApplication", "FAQPage"},
        )

        faq = next(item for item in graph if item["@type"] == "FAQPage")
        body = html.unescape(response.content.decode())
        for question in faq["mainEntity"]:
            self.assertIn(question["name"], body)
            self.assertIn(question["acceptedAnswer"]["text"], body)

    def test_robots_is_indexable(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, 'name="robots" content="index,follow"')

    def test_french_structured_data_uses_the_active_language(self) -> None:
        response = self.client.get("/fr/")
        graph = _json_ld_payloads(response)[0]["@graph"]

        website = next(item for item in graph if item["@type"] == "WebSite")
        application = next(item for item in graph if item["@type"] == "SoftwareApplication")
        self.assertEqual(website["inLanguage"], "fr")
        self.assertIn("Plateforme en tant que service open source", application["description"])


class WaitlistTests(TestCase):
    def test_signup_stores_normalized_email(self) -> None:
        response = self.client.post(
            reverse("pages:waitlist"),
            {"email": " Alice@Example.COM ", "consent": "on"},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.redirect_chain,
            [(f"{reverse('pages:home')}#waitlist", 302)],
        )
        self.assertIn("you're on the list", html.unescape(response.content.decode()))
        entry = WaitlistEntry.objects.get()
        self.assertEqual(entry.email, "alice@example.com")
        self.assertEqual(entry.source, "home")
        self.assertEqual(str(entry), "alice@example.com")

    def test_duplicate_signup_is_idempotent(self) -> None:
        WaitlistEntry.objects.create(email="alice@example.com", source="home")

        response = self.client.post(
            reverse("pages:waitlist"),
            {"email": "alice@example.com", "consent": "on"},
        )

        self.assertRedirects(
            response,
            f"{reverse('pages:home')}#waitlist",
            fetch_redirect_response=False,
        )
        self.assertEqual(WaitlistEntry.objects.count(), 1)

    def test_consent_is_required(self) -> None:
        response = self.client.post(
            reverse("pages:waitlist"),
            {"email": "alice@example.com"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(
            response,
            "Please accept the privacy notice to join the waitlist.",
            status_code=400,
        )
        self.assertEqual(WaitlistEntry.objects.count(), 0)

    def test_invalid_email_is_rejected(self) -> None:
        response = self.client.post(
            reverse("pages:waitlist"),
            {"email": "not-an-email", "consent": "on"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(WaitlistEntry.objects.count(), 0)

    def test_honeypot_submission_is_ignored(self) -> None:
        response = self.client.post(
            reverse("pages:waitlist"),
            {"email": "bot@example.com", "consent": "on", "website": "spam"},
        )

        self.assertRedirects(
            response,
            f"{reverse('pages:home')}#waitlist",
            fetch_redirect_response=False,
        )
        self.assertEqual(WaitlistEntry.objects.count(), 0)

    def test_french_signup_redirects_to_french_home(self) -> None:
        response = self.client.post(
            "/fr/waitlist/",
            {"email": "alice@example.com", "consent": "on"},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.redirect_chain, [("/fr/#waitlist", 302)])
        self.assertContains(response, "Merci")
        self.assertTrue(WaitlistEntry.objects.filter(email="alice@example.com").exists())

    def test_get_redirects_to_the_waitlist_form(self) -> None:
        response = self.client.get(reverse("pages:waitlist"))

        self.assertRedirects(
            response,
            f"{reverse('pages:home')}#waitlist",
            fetch_redirect_response=False,
        )

    def test_success_state_requires_a_submission(self) -> None:
        response = self.client.get(reverse("pages:home"), {"waitlist": "submitted"})

        self.assertNotContains(response, "you're on the list")


class WaitlistAdminTests(TestCase):
    def setUp(self) -> None:
        self.admin_user = UserFactory.create(is_staff=True, is_superuser=True)
        self.client.force_login(self.admin_user)
        self.entry = WaitlistEntry.objects.create(email="admin@example.com", source="home")

    def test_changelist_and_read_only_detail(self) -> None:
        changelist = self.client.get(reverse("admin:pages_waitlistentry_changelist"))
        self.assertEqual(changelist.status_code, 200)
        self.assertContains(changelist, "admin@example.com")

        detail = self.client.get(reverse("admin:pages_waitlistentry_change", args=[self.entry.pk]))
        self.assertEqual(detail.status_code, 200)

    def test_add_is_refused(self) -> None:
        response = self.client.get(reverse("admin:pages_waitlistentry_add"))

        self.assertEqual(response.status_code, 403)


class SitemapAndRobotsTests(TestCase):
    def test_sitemap_contains_only_public_pages(self) -> None:
        response = self.client.get("/sitemap.xml")

        self.assertEqual(response.status_code, 200)
        self.assertIn("application/xml", response["Content-Type"])
        body = response.content.decode()
        self.assertIn("https://tikloud.test/", body)
        self.assertIn("https://tikloud.test/privacy/", body)
        self.assertIn("https://tikloud.test/terms/", body)
        self.assertIn("https://tikloud.test/fr/", body)
        self.assertIn('hreflang="fr"', body)
        self.assertNotIn("/accounts/", body)

        locations = re.findall(r"<loc>([^<]+)</loc>", body)
        self.assertEqual(len(locations), 6)
        self.assertEqual(len(locations), len(set(locations)))
        self.assertNotIn("/admin/", body)

    def test_robots_points_to_sitemap_and_blocks_private_areas(self) -> None:
        response = self.client.get("/robots.txt")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/plain", response["Content-Type"])
        body = response.content.decode()
        self.assertIn("Allow: /", body)
        self.assertIn("Disallow: /admin/", body)
        self.assertIn("Disallow: /accounts/", body)
        self.assertIn("Disallow: /waitlist/", body)
        self.assertIn("Sitemap: https://tikloud.test/sitemap.xml", body)


class LegalPageTests(TestCase):
    def test_privacy_notice_renders(self) -> None:
        response = self.client.get(reverse("pages:privacy"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "pages/privacy.html")
        self.assertContains(response, "Privacy notice")
        self.assertContains(response, "Ti Kloud association")
        self.assertContains(response, "no analytics")

    def test_terms_render(self) -> None:
        response = self.client.get(reverse("pages:terms"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "pages/terms.html")
        self.assertContains(response, "Terms of use")
        self.assertContains(response, "MIT license")

    def test_legal_pages_have_breadcrumb_structured_data(self) -> None:
        response = self.client.get(reverse("pages:privacy"))
        payloads = _json_ld_payloads(response)

        self.assertEqual(payloads[0]["@type"], "BreadcrumbList")


class AuthenticationPageRobotsTests(TestCase):
    def test_login_is_noindex(self) -> None:
        response = self.client.get(reverse("accounts:login"))

        self.assertContains(response, 'name="robots" content="noindex,follow"')

    def test_profile_is_noindex(self) -> None:
        self.client.force_login(UserFactory.create())

        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, 'name="robots" content="noindex,follow"')

    def test_404_is_noindex(self) -> None:
        response = self.client.get("/this-page-does-not-exist/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'name="robots" content="noindex,follow"', status_code=404)


class InternationalizationTests(TestCase):
    def test_document_language_is_english(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, 'lang="en"')

    @override_settings(LANGUAGES=[("en", "English")])
    def test_language_switcher_is_hidden_with_one_language(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertNotContains(response, 'name="language"')

    def test_language_switcher_renders_for_the_default_languages(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, 'name="language"')
        self.assertContains(response, "English")
        self.assertContains(response, "Français")

    @override_settings(LANGUAGES=[("en", "English"), ("zh-hans", "Simplified Chinese")])
    def test_language_switcher_renders_for_multiple_languages(self) -> None:
        response = self.client.get(reverse("pages:home"))
        action = reverse("set_language")

        self.assertContains(response, 'name="language"')
        self.assertContains(response, 'value="zh-hans"')
        self.assertContains(response, "简体中文")
        self.assertContains(response, f'action="{action}"')

    @override_settings(LANGUAGES=[("en", "English"), ("zh-hans", "Simplified Chinese")])
    def test_set_language_sets_cookie_and_redirects(self) -> None:
        response = self.client.post(
            reverse("set_language"),
            {"language": "zh-hans", "next": reverse("pages:home")},
        )

        self.assertRedirects(response, "/zh-hans/", fetch_redirect_response=False)
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, "zh-hans")

    def test_set_language_switches_to_french(self) -> None:
        response = self.client.post(
            reverse("set_language"),
            {"language": "fr", "next": reverse("pages:home")},
        )

        self.assertRedirects(response, "/fr/", fetch_redirect_response=False)
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, "fr")

    def test_set_language_ignores_unknown_language(self) -> None:
        response = self.client.post(
            reverse("set_language"),
            {"language": "xx", "next": reverse("pages:home")},
        )

        self.assertRedirects(response, reverse("pages:home"), fetch_redirect_response=False)
        self.assertNotIn(settings.LANGUAGE_COOKIE_NAME, response.cookies)

    def test_theme_labels_are_translatable(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, "data-theme-label-template")
        self.assertContains(response, 'data-theme-label="Light"')

    def test_french_homepage_is_translated(self) -> None:
        response = self.client.get("/fr/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'lang="fr"')
        self.assertContains(response, "Accès anticipé")
        self.assertContains(response, "Déployez des applications web depuis Git")
        self.assertContains(response, 'href="https://tikloud.test/fr/"')
        self.assertContains(response, 'property="og:locale" content="fr_FR"')

    def test_french_privacy_notice_is_translated(self) -> None:
        response = self.client.get("/fr/privacy/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Politique de confidentialité")
        self.assertContains(response, "association Ti Kloud")
