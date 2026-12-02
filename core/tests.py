import csv
import html
import io
import json
import re
from datetime import date
from xml.etree import ElementTree as ET

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation
from openpyxl import load_workbook

from catalog.models import Estate, EstateImage, Vehicle
from core import seasons
from core.data_transfer import DATASETS, XLSX_CONTENT_TYPE
from core.marketing import marketing_snapshot, results_snapshot
from core.models import (
    Booking,
    ContactInquiry,
    EventRecord,
    NotificationRead,
    ServiceRequest,
    Testimonial,
)
from core.views import _bulk_actions


class DashboardImportExportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = get_user_model().objects.create_user(
            username="staff", email="staff@example.com", password="pass", is_staff=True
        )
        cls.estate = Estate.objects.create(
            name="Test Estate",
            slug="test-estate",
            country="FR",
            region="Provence",
            city="Amboise",
            description="A test estate",
            capacity=100,
            price_from="5000.00",
            is_published=True,
        )

    def setUp(self):
        self.client.force_login(self.staff)

    def _booking(self, name="Alice Example"):
        return Booking.objects.create(
            estate=self.estate,
            full_name=name,
            email="alice@example.com",
            wedding_date="2027-06-15",
            guest_count=80,
            status=Booking.Status.CONFIRMED,
            quoted_estate_total="9000.00",
        )

    def test_public_estate_pages_render(self):
        self.assertEqual(self.client.get(reverse("catalog:estates")).status_code, 200)
        self.assertEqual(self.client.get(self.estate.get_absolute_url()).status_code, 200)

    def _estate_form_data(self, name, slug, **overrides):
        data = {
            "name": name,
            "slug": slug,
            "estate_type": "castle",
            "country": "FR",
            "region": "Provence",
            "city": "Amboise",
            "description": "A test estate",
            "capacity": 100,
            "price_from": "5000.00",
            "is_published": "on",
        }
        data.update(overrides)
        return data

    def _extra_estates(self, count):
        created = []
        for index in range(count):
            created.append(Estate.objects.create(
                name=f"Extra Estate {index + 1}",
                slug=f"extra-estate-{index + 1}",
                country="IT",
                region="Tuscany",
                city="Florence",
                description="Another test estate",
                capacity=80,
                price_from="4000.00",
                is_published=True,
            ))
        return created

    def test_estate_create_save_redirects_to_list(self):
        response = self.client.post(
            reverse("core:estate-create"),
            self._estate_form_data("Created Estate", "created-estate"),
        )

        self.assertRedirects(response, reverse("core:estate-list"))
        self.assertTrue(Estate.objects.filter(slug="created-estate").exists())

    def test_estate_update_save_redirects_to_list(self):
        response = self.client.post(
            reverse("core:estate-update", args=[self.estate.pk]),
            self._estate_form_data("Updated Estate", "updated-estate", estate_type="palace"),
        )

        self.assertRedirects(response, reverse("core:estate-list"))
        self.estate.refresh_from_db()
        self.assertEqual(self.estate.name, "Updated Estate")
        self.assertEqual(self.estate.estate_type, "palace")

    def test_estate_delete_confirmation_redirects_to_list(self):
        response = self.client.post(
            reverse("core:estate-delete", args=[self.estate.pk])
        )

        self.assertRedirects(response, reverse("core:estate-list"))
        self.assertFalse(Estate.objects.filter(pk=self.estate.pk).exists())

    def test_estate_list_has_bulk_selection_and_actions(self):
        response = self.client.get(reverse("core:estate-list"))

        self.assertContains(
            response,
            f'action="{reverse("core:dashboard-bulk", args=["catalog.estate"])}"',
        )
        self.assertContains(response, 'name="selected_ids"')
        self.assertContains(response, 'data-select-all')
        self.assertContains(response, 'id="bulkActionSelect"')
        self.assertContains(response, 'id="bulkActionApply"')
        for value in ["set_true:is_published", "set_false:is_published", "delete"]:
            self.assertContains(response, f'value="{value}"')

    def test_bulk_action_can_unpublish_multiple_estates(self):
        extra = Estate.objects.create(
            name="Bulk Estate",
            slug="bulk-estate",
            country="IT",
            region="Tuscany",
            description="Another test estate",
            capacity=80,
            price_from="4000.00",
            is_published=True,
        )
        response = self.client.post(
            reverse("core:dashboard-bulk", args=["catalog.estate"]),
            {
                "selected_ids": [self.estate.pk, extra.pk],
                "action": "set_false:is_published",
            },
        )

        self.assertRedirects(response, reverse("core:estate-list"))
        self.estate.refresh_from_db()
        extra.refresh_from_db()
        self.assertFalse(self.estate.is_published)
        self.assertFalse(extra.is_published)

    def test_bulk_delete_removes_only_selected_estates(self):
        unselected = Estate.objects.create(
            name="Keep Estate",
            slug="keep-estate",
            country="ES",
            region="Andalusia",
            description="Keep this estate",
            capacity=60,
            price_from="3000.00",
            is_published=False,
        )
        response = self.client.post(
            reverse("core:dashboard-bulk", args=["catalog.estate"]),
            {
                "selected_ids": [self.estate.pk],
                "action": "delete",
            },
        )

        self.assertRedirects(response, reverse("core:estate-list"))
        self.assertFalse(Estate.objects.filter(pk=self.estate.pk).exists())
        self.assertTrue(Estate.objects.filter(pk=unselected.pk).exists())

    def test_bulk_action_requires_selection_and_valid_action(self):
        bulk_url = reverse("core:dashboard-bulk", args=["catalog.estate"])

        response = self.client.post(bulk_url, {"action": "delete"})
        self.assertRedirects(response, reverse("core:estate-list"))
        self.assertTrue(Estate.objects.filter(pk=self.estate.pk).exists())

        response = self.client.post(
            bulk_url,
            {"selected_ids": [self.estate.pk], "action": "set_true:not_a_field"},
        )
        self.assertRedirects(response, reverse("core:estate-list"))
        self.estate.refresh_from_db()
        self.assertTrue(self.estate.is_published)

    def test_bulk_actions_include_is_active_for_models_with_that_field(self):
        values = [action["value"] for action in _bulk_actions(get_user_model())]

        self.assertIn("set_true:is_active", values)
        self.assertIn("set_false:is_active", values)

    def test_list_paginates_by_twenty_four_by_default(self):
        self._extra_estates(24)
        response = self.client.get(reverse("core:estate-list"))

        self.assertContains(response, "24 / 25 records")
        self.assertContains(response, 'name="selected_ids"', count=24)
        self.assertContains(response, 'href="?page=2"')

    def test_second_page_shows_remaining_records(self):
        self._extra_estates(24)
        response = self.client.get(reverse("core:estate-list"), {"page": "2"})

        self.assertContains(response, "1 / 25 records")
        self.assertContains(response, 'name="selected_ids"', count=1)

    def test_list_search_filters_records_across_text_fields(self):
        Estate.objects.create(
            name="Porto Castle",
            slug="porto-castle",
            country="PT",
            region="Douro",
            city="Porto",
            description="Riverside estate",
            capacity=50,
            price_from="3000.00",
            is_published=True,
        )
        response = self.client.get(reverse("core:estate-list"), {"q": "Porto"})

        self.assertContains(response, "Porto Castle")
        self.assertNotContains(response, "Test Estate")

    def test_list_search_input_is_live_ready(self):
        response = self.client.get(reverse("core:estate-list"))

        self.assertContains(response, 'id="dashboardSearch"')
        self.assertContains(response, "data-live-filter")
        self.assertContains(response, 'id="dashboardResults"')
        self.assertContains(response, "data-dashboard-page")

    def test_list_search_returns_results_partial_for_ajax(self):
        Estate.objects.create(
            name="Porto Castle",
            slug="porto-castle",
            country="PT",
            region="Douro",
            city="Porto",
            description="Riverside estate",
            capacity=50,
            price_from="3000.00",
            is_published=True,
        )
        response = self.client.get(
            reverse("core:estate-list"),
            {"q": "Porto"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Porto Castle")
        self.assertNotContains(response, "<html")
        self.assertNotContains(response, 'id="dashboardSearch"')
        self.assertNotContains(response, 'id="bulkActionForm"')

    def test_list_filter_narrows_by_boolean_field(self):
        Estate.objects.create(
            name="Hidden Estate",
            slug="hidden-estate",
            country="PT",
            region="Douro",
            city="Lisbon",
            description="Hidden estate",
            capacity=40,
            price_from="2000.00",
            is_published=False,
        )
        response = self.client.get(
            reverse("core:estate-list"), {"filter_is_published": "false"}
        )

        self.assertContains(response, "Hidden Estate")
        self.assertNotContains(response, "Test Estate")

    def test_statistics_page_has_structured_chart_payload(self):
        self._booking()
        response = self.client.get(reverse("core:statistics"))
        self.assertEqual(response.status_code, 200)

        match = re.search(
            r'<script id="statistics-charts" type="application/json">(.*?)</script>',
            response.content.decode(),
            re.S,
        )
        self.assertIsNotNone(match)
        payload = json.loads(html.unescape(match.group(1)))

        self.assertEqual(payload["summary"][0]["label"], "Bookings")
        self.assertEqual(payload["summary"][0]["value"], 1)
        self.assertTrue(payload["chart_sections"])
        self.assertEqual(payload["chart_sections"][0]["id"], "bookings-inquiries")
        self.assertTrue(payload["chart_sections"][0]["icon"])
        bookings_chart = payload["chart_sections"][0]["charts"][0]
        self.assertEqual(bookings_chart["id"], "bookings-by-estate")
        self.assertEqual(bookings_chart["labels"], ["Test Estate"])
        self.assertEqual(bookings_chart["data"], [1])

    def test_statistics_page_has_section_tabs(self):
        response = self.client.get(reverse("core:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'role="tablist"')
        self.assertContains(response, 'id="tab-bookings-inquiries"')
        self.assertContains(response, 'id="panel-bookings-inquiries"')
        self.assertContains(response, 'data-tab-target="panel-service-requests"')
        self.assertContains(response, 'aria-selected="true"', count=1)

    def test_dashboard_sidebar_has_icons_logo_and_collapse_control(self):
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="dashboardTitleBar"')
        self.assertContains(response, 'id="sidebarToggle"')
        self.assertContains(response, "styles.css?v=")
        self.assertContains(response, 'sidebar-logo-icon')
        self.assertContains(response, 'brand/icon')
        self.assertContains(response, 'brand/logo-alt')
        self.assertContains(response, "sidebar-link flex items-center gap-3")
        self.assertContains(response, "fa-solid fa-chart-simple")
        self.assertContains(response, "sidebar-collapsed")

    def test_dashboard_titlebar_has_display_tools_and_user_menu(self):
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-theme-toggle")
        self.assertContains(response, "data-lang-toggle")
        self.assertContains(response, 'id="dashboardLanguageMenu"')
        self.assertContains(response, reverse("set_language"))
        self.assertContains(response, "Português")
        self.assertContains(response, 'data-popover-menu="dashboardUserMenu"')
        self.assertContains(response, 'id="dashboardUserMenu"')
        self.assertContains(response, reverse("accounts:profile"))
        self.assertContains(response, reverse("accounts:logout"))

    def test_notification_bell_opens_dropdown_with_clickable_notification(self):
        booking = Booking.objects.create(
            estate=self.estate,
            full_name="Notify Me",
            email="notify@example.com",
            wedding_date="2027-08-12",
            guest_count=40,
            status=Booking.Status.ENQUIRY,
        )
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-popover-menu="dashboardNotificationsMenu"')
        self.assertContains(response, 'id="dashboardNotificationsMenu"')
        self.assertContains(response, 'class="notification-badge"')
        self.assertContains(response, reverse("core:booking-update", args=[booking.pk]))
        self.assertContains(response, "Notify Me")
        self.assertContains(response, reverse("core:notifications-mark-read"))
        self.assertContains(response, "Mark all as read")

        mark_url = reverse("core:notifications-mark-read")
        response = self.client.post(mark_url, {"next": reverse("core:dashboard")})
        self.assertRedirects(response, reverse("core:dashboard"))
        self.assertEqual(NotificationRead.objects.filter(user=self.staff).count(), 1)

        after = self.client.get(reverse("core:dashboard"))
        self.assertEqual(after.context["notification_count"], 0)
        self.assertNotContains(after, "Notify Me")

    def test_generic_detail_page_and_table_link(self):
        booking = self._booking()
        detail_url = reverse("core:dashboard-detail", args=["core.booking", booking.pk])
        list_response = self.client.get(reverse("core:booking-list"))
        self.assertContains(list_response, detail_url)
        self.assertContains(list_response, "fa-arrow-right-long")
        self.assertContains(list_response, 'id="rowActionsMenu_1"')
        self.assertContains(list_response, 'data-popover-menu="rowActionsMenu_1"')
        self.assertContains(list_response, reverse("core:booking-update", args=[booking.pk]))
        self.assertContains(list_response, reverse("core:booking-delete", args=[booking.pk]))

        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alice Example")
        self.assertContains(response, "Wedding date")
        self.assertContains(response, reverse("core:booking-update", args=[booking.pk]))

        missing = reverse("core:dashboard-detail", args=["core.unknown", booking.pk])
        self.assertEqual(self.client.get(missing).status_code, 404)

    def test_list_tables_show_relevant_dataset_columns(self):
        self._booking()

        estates = self.client.get(reverse("core:estate-list"))
        for label in ["Country", "Estate type", "Region", "City", "Capacity", "Price from", "Published"]:
            self.assertContains(estates, label)
        for value in ["France", "Castle", "Provence", "Amboise", "100", "5000.00"]:
            self.assertContains(estates, value)

        bookings = self.client.get(reverse("core:booking-list"))
        for label in ["Wedding date", "Guest count", "Status", "Quoted total"]:
            self.assertContains(bookings, label)
        for value in ["2027-06-15", "80", "Confirmed", "9000.00"]:
            self.assertContains(bookings, value)

    def test_list_view_has_import_button_and_export_format_dropdown(self):
        response = self.client.get(reverse("core:booking-list"))
        export_url = reverse("core:dashboard-export", args=["core.booking"])

        self.assertContains(response, reverse("core:dashboard-import", args=["core.booking"]))
        self.assertContains(response, f'href="{export_url}?format=csv"')
        self.assertContains(response, f'href="{export_url}?format=xlsx"')
        self.assertContains(response, 'class="dashboard-outline-button"', count=3)
        self.assertContains(response, 'id="bulkActionApply"')
        self.assertContains(response, 'data-popover-menu="exportFormatMenu"')
        self.assertContains(response, 'aria-haspopup="true"')
        self.assertContains(response, "CSV")
        self.assertContains(response, "XLSX")
        self.assertContains(response, "Import")
        self.assertContains(response, "Export")
        self.assertNotContains(response, 'name="format"')

    def test_import_page_has_single_file_input_and_no_format_selector(self):
        response = self.client.get(reverse("core:dashboard-import", args=["core.booking"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="data_file"')
        self.assertContains(response, "Data file")
        self.assertContains(response, "XLSX")
        self.assertNotContains(response, 'name="format"')
        self.assertNotContains(response, "File format")

    def test_export_then_import_restores_records(self):
        original = self._booking()
        export_url = reverse("core:dashboard-export", args=["core.booking"])
        response = self.client.get(export_url)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        rows = list(csv.reader(io.StringIO(response.content.decode())))
        self.assertEqual(rows[0][0], "id")
        self.assertIn("full_name", rows[0])
        self.assertEqual(len(rows), 2)

        original_pk = original.pk
        Booking.objects.all().delete()
        self.assertEqual(Booking.objects.count(), 0)

        upload = SimpleUploadedFile(
            "bookings.csv", response.content, content_type="text/csv"
        )
        import_url = reverse("core:dashboard-import", args=["core.booking"])
        response = self.client.post(import_url, {"csv_file": upload}, follow=True)
        self.assertEqual(response.status_code, 200)
        restored = Booking.objects.get(pk=original_pk)
        self.assertEqual(restored.full_name, "Alice Example")
        self.assertEqual(restored.estate, self.estate)
        self.assertEqual(restored.status, Booking.Status.CONFIRMED)

    def test_xlsx_export_then_import_restores_records(self):
        original = self._booking()
        export_url = reverse("core:dashboard-export", args=["core.booking"])
        response = self.client.get(export_url, {"format": "xlsx"})
        self.assertEqual(response["Content-Type"], XLSX_CONTENT_TYPE)

        workbook = load_workbook(io.BytesIO(response.content), read_only=True, data_only=True)
        rows = list(workbook.active.iter_rows(values_only=True))
        self.assertEqual(rows[0][0], "id")
        self.assertIn("full_name", rows[0])
        workbook.close()

        original_pk = original.pk
        Booking.objects.all().delete()

        upload = SimpleUploadedFile(
            "bookings.xlsx", response.content, content_type=XLSX_CONTENT_TYPE
        )
        import_url = reverse("core:dashboard-import", args=["core.booking"])
        response = self.client.post(
            import_url,
            {"data_file": upload},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        restored = Booking.objects.get(pk=original_pk)
        self.assertEqual(restored.full_name, "Alice Example")
        self.assertEqual(restored.estate, self.estate)
        self.assertEqual(restored.status, Booking.Status.CONFIRMED)

    def test_new_row_without_id_is_created(self):
        csv_text = (
            "id,user,estate,full_name,email,wedding_date,guest_count,message,"
            "status,quoted_estate_total\r\n"
            f",,{self.estate.pk},Bob Example,bob@example.com,2027-08-20,50,,enquiry,7000.00\r\n"
        )
        upload = SimpleUploadedFile("new.csv", csv_text.encode(), content_type="text/csv")
        response = self.client.post(
            reverse("core:dashboard-import", args=["core.booking"]),
            {"csv_file": upload},
        )
        self.assertEqual(response.status_code, 302)
        created = Booking.objects.get(full_name="Bob Example")
        self.assertEqual(created.guest_count, 50)

    def test_invalid_file_rolls_back_everything(self):
        csv_text = (
            "id,user,estate,full_name,email,wedding_date,guest_count,message,"
            "status,quoted_estate_total\r\n"
            f",,{self.estate.pk},Good Row,good@example.com,2027-08-20,50,,enquiry,7000.00\r\n"
            f",,{self.estate.pk},,bad@example.com,2027-08-20,50,,enquiry,7000.00\r\n"
        )
        upload = SimpleUploadedFile("bad.csv", csv_text.encode(), content_type="text/csv")
        response = self.client.post(
            reverse("core:dashboard-import", args=["core.booking"]),
            {"csv_file": upload},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "was not completed")
        self.assertEqual(Booking.objects.count(), 0)

    def test_every_dashboard_list_renders_bulk_action_controls(self):
        for model_key, dataset in DATASETS.items():
            with self.subTest(model_key=model_key):
                response = self.client.get(reverse(dataset["list_url_name"]))
                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response,
                    f'action="{reverse("core:dashboard-bulk", args=[model_key])}"',
                )
                self.assertContains(response, 'id="bulkActionApply"')
                self.assertContains(response, 'id="dashboardSearch"')

    def test_every_dashboard_dataset_exposes_both_export_formats(self):
        for model_key in DATASETS:
            with self.subTest(model_key=model_key, file_format="csv"):
                response = self.client.get(
                    reverse("core:dashboard-export", args=[model_key])
                )
                self.assertEqual(response.status_code, 200)
                first_line = response.content.decode().splitlines()[0]
                self.assertTrue(first_line.startswith("id,"))

            with self.subTest(model_key=model_key, file_format="xlsx"):
                response = self.client.get(
                    reverse("core:dashboard-export", args=[model_key]),
                    {"format": "xlsx"},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response["Content-Type"], XLSX_CONTENT_TYPE)
                workbook = load_workbook(
                    io.BytesIO(response.content), read_only=True, data_only=True
                )
                self.assertEqual(workbook.active["A1"].value, "id")
                workbook.close()

    def test_unknown_dataset_is_404(self):
        response = self.client.get(reverse("core:dashboard-export", args=["core.user"]))
        self.assertEqual(response.status_code, 404)

    def test_non_staff_cannot_export(self):
        other = get_user_model().objects.create_user(
            username="other", email="other@example.com", password="pass"
        )
        self.client.force_login(other)
        response = self.client.get(reverse("core:dashboard-export", args=["core.booking"]))
        self.assertEqual(response.status_code, 403)


class PublicHomeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for index in range(1, 8):
            Estate.objects.create(
                name=f"Estate {index:02d}",
                slug=f"estate-{index:02d}",
                country="FR",
                region="Provence",
                description=f"Description {index}",
                capacity=100,
                price_from="5000.00",
                is_published=True,
            )

    def test_home_limits_collection_to_six_estates(self):
        response = self.client.get(reverse("base:home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["estates"]), 6)
        self.assertContains(response, "Estate 01")
        self.assertContains(response, "Estate 06")
        self.assertNotContains(response, "Estate 07")

    def test_home_collection_has_view_all_link_and_no_country_filter(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(response, "View all estates")
        self.assertContains(response, f'href="{reverse("catalog:estates")}"')
        self.assertNotContains(response, 'data-filter')
        self.assertNotContains(response, 'data-estate-country')
        self.assertNotContains(response, 'data-country-link')
        self.assertNotContains(response, 'id="filters"')

    def test_navbar_has_no_results_or_reviews_links(self):
        response = self.client.get(reverse("base:home"))
        results_url = reverse("core:results")
        reviews_url = reverse("core:reviews")

        self.assertNotContains(
            response,
            f'<a href="{results_url}" class="hover:text-[#dccba7]">Results</a>',
        )
        self.assertNotContains(
            response,
            f'<a href="{reviews_url}" class="hover:text-[#dccba7]">Reviews</a>',
        )
        self.assertNotContains(
            response,
            f'<a class="block" href="{results_url}">2025 results</a>',
        )
        self.assertNotContains(
            response,
            f'<a class="block" href="{reviews_url}">Reviews</a>',
        )


class MarketingSnapshotTests(TestCase):
    def test_empty_event_records_use_complete_default_snapshot(self):
        snapshot = results_snapshot()

        self.assertEqual(snapshot["total"], 52)
        self.assertEqual(snapshot["guests"], 12519)
        self.assertEqual(snapshot["average_guests"], 241)
        self.assertEqual(snapshot["estate_count"], 24)
        self.assertEqual(
            [month["count"] for month in snapshot["months"]],
            [1, 2, 3, 4, 5, 6, 8, 9, 7, 4, 2, 1],
        )
        self.assertEqual(snapshot["peak_month"]["label"], "Aug")
        self.assertEqual(snapshot["peak_month"]["count"], 9)
        self.assertEqual(
            [(row["code"], row["total"]) for row in snapshot["by_country"]],
            [("FR", 24), ("IT", 13), ("ES", 9), ("PT", 4), ("DE", 2)],
        )
        self.assertEqual(
            [(row["estate__name"], row["total"]) for row in snapshot["by_estate"]],
            [
                ("Chateau de Lumiere", 6),
                ("Villa Toscana Serenita", 5),
                ("Chateau de Provence", 5),
                ("Palacio de Sevilla", 4),
                ("Palazzo del Lago", 4),
                ("Castello Umbro", 3),
            ],
        )
        self.assertEqual(
            sum(month["count"] for month in snapshot["months"]),
            snapshot["total"],
        )
        self.assertEqual(sum(row["total"] for row in snapshot["by_country"]), snapshot["total"])

        home_snapshot = marketing_snapshot()
        self.assertEqual(home_snapshot["rating_average"], 4.5)
        self.assertEqual(home_snapshot["testimonial_count"], 0)

    def test_public_pages_render_with_empty_marketing_tables(self):
        for url_name in ["base:home", "core:results", "core:reviews"]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)

    def test_results_page_renders_default_breakdowns(self):
        response = self.client.get(reverse("core:results"))

        self.assertContains(response, "Chateau de Lumiere")
        self.assertContains(response, "Villa Toscana Serenita")
        self.assertContains(response, "Aug")
        self.assertNotContains(
            response,
            "Country results will appear once the first 2025 records are published.",
        )

    def test_results_snapshot_uses_real_records_when_available(self):
        estate = Estate.objects.create(
            name="Marketing Estate",
            slug="marketing-estate",
            country="FR",
            region="Provence",
            description="A test estate",
            capacity=100,
            price_from="5000.00",
            is_published=True,
        )
        EventRecord.objects.create(
            reference="ER-2025-001",
            estate=estate,
            country="FR",
            event_date="2025-06-15",
            guest_count=100,
        )
        EventRecord.objects.create(
            reference="ER-2025-002",
            estate=estate,
            country="FR",
            event_date="2025-08-20",
            guest_count=80,
        )

        snapshot = results_snapshot()

        self.assertEqual(snapshot["total"], 2)
        self.assertEqual(snapshot["guests"], 180)
        self.assertEqual(snapshot["average_guests"], 90)
        self.assertEqual(snapshot["estate_count"], 1)
        self.assertEqual(snapshot["by_country"][0]["code"], "FR")
        self.assertEqual(snapshot["by_country"][0]["total"], 2)
        self.assertEqual(snapshot["by_estate"][0]["estate__name"], "Marketing Estate")
        self.assertEqual(snapshot["by_estate"][0]["total"], 2)
        self.assertEqual(
            [month["count"] for month in snapshot["months"]],
            [1 if month in (6, 8) else 0 for month in range(1, 13)],
        )


class EventRecordTests(TestCase):
    def test_event_record_is_generic_with_a_wedding_default(self):
        record = EventRecord.objects.create(
            reference="ER-2025-100",
            event_date="2025-05-01",
            client_names="Alex & Sam",
        )

        self.assertEqual(EventRecord._meta.label_lower, "core.eventrecord")
        self.assertEqual(record.event_type, "wedding")
        self.assertEqual(record.get_event_type_display(), "Wedding")
        self.assertEqual(record.client_names, "Alex & Sam")
        self.assertEqual(
            EventRecord._meta.get_field("estate").remote_field.related_name,
            "event_records",
        )

    def test_event_record_dashboard_uses_generic_dataset_and_labels(self):
        staff = get_user_model().objects.create_user(
            username="staff", email="staff@example.com", password="pass", is_staff=True
        )
        self.client.force_login(staff)

        response = self.client.get(reverse("core:event-record-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["model_key"], "core.eventrecord")
        self.assertContains(response, "Event Records")
        self.assertContains(response, "Event type")
        self.assertNotContains(response, "Wedding Records")

    def test_results_page_uses_event_language(self):
        response = self.client.get(reverse("core:results"))

        self.assertContains(response, "Events celebrated")
        self.assertContains(response, "Events per month")
        self.assertNotContains(response, "Weddings celebrated")
        self.assertNotContains(response, "Weddings per month")


class ContactPageTests(TestCase):
    def test_contact_page_has_tabs_forms_and_information_panel(self):
        response = self.client.get(reverse("core:contact"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_tab"], "enquiry")
        for needle in [
            'role="tablist"',
            'id="tabEnquiryBtn"',
            'id="tabRequestBtn"',
            'aria-labelledby="tabEnquiryBtn"',
            'aria-labelledby="tabRequestBtn" hidden',
            'name="form_type" value="enquiry"',
            'name="form_type" value="request"',
            "hello@castleforever.com",
            "What happens next",
            "privacy policy",
        ]:
            self.assertContains(response, needle)
        self.assertRegex(response.content.decode(), r'id="tabEnquiryBtn"[^>]*aria-selected="true"')
        self.assertRegex(response.content.decode(), r'id="tabRequestBtn"[^>]*aria-selected="false"')

    def test_tab_query_selects_service_request_panel(self):
        response = self.client.get(reverse("core:contact"), {"tab": "request"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_tab"], "request")
        self.assertRegex(response.content.decode(), r'id="tabRequestBtn"[^>]*aria-selected="true"')
        self.assertContains(response, 'aria-labelledby="tabEnquiryBtn" hidden')
        self.assertNotContains(response, 'aria-labelledby="tabRequestBtn" hidden')

    def test_needs_redirects_to_request_tab(self):
        response = self.client.get(reverse("core:needs"))

        self.assertRedirects(response, "/contact/?tab=request")

    def test_enquiry_submission_saves_and_shows_confirmation(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "form_type": "enquiry",
                "enquiry-full_name": "Alice Example",
                "enquiry-email": "alice@example.com",
                "enquiry-subject": "A question",
                "enquiry-message": "Do you have dates in June?",
            },
            follow=True,
        )

        self.assertEqual(response.redirect_chain, [("/contact/?tab=enquiry", 302)])
        self.assertEqual(ContactInquiry.objects.count(), 1)
        self.assertContains(response, "Thank you. Your message has been received.")
        self.assertContains(response, "fa-circle-check")

    def test_service_request_submission_saves_and_shows_confirmation(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "form_type": "request",
                "request-full_name": "Bob Example",
                "request-email": "bob@example.com",
                "request-phone": "+33 1 00 00 00 00",
                "request-destination": "FR",
                "request-event_type": "wedding",
                "request-event_date": "2027-06-15",
                "request-guest_count": "120",
                "request-budget": "30000",
                "request-needs": "We are looking for a castle in the Loire Valley.",
            },
            follow=True,
        )

        self.assertEqual(response.redirect_chain, [("/contact/?tab=request", 302)])
        self.assertEqual(ServiceRequest.objects.count(), 1)
        self.assertContains(response, "Thank you. We have received your request.")

    def test_invalid_enquiry_shows_errors_and_keeps_enquiry_tab(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "form_type": "enquiry",
                "enquiry-full_name": "Alice Example",
                "enquiry-email": "",
                "enquiry-subject": "",
                "enquiry-message": "Hello",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_tab"], "enquiry")
        self.assertContains(response, "This field is required.")
        self.assertEqual(ContactInquiry.objects.count(), 0)


class PaymentApproachPageTests(TestCase):
    def test_approach_page_uses_light_layout_without_image_hero(self):
        response = self.client.get(reverse("base:approach"))
        content = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'class="hero')
        self.assertNotContains(response, 'section class="bg-forest text-white')
        self.assertContains(response, 'bg-[#F0EDE5] border-b')
        self.assertEqual(content.count("Your dream day. Your own pace."), 1)

    def test_approach_page_has_one_consistent_payment_calculator(self):
        response = self.client.get(reverse("base:approach"))
        content = response.content.decode()

        for field_id in ["deposit", "price", "years", "monthly"]:
            self.assertEqual(content.count(f'id="{field_id}"'), 1)
        self.assertContains(response, "price - deposit")
        self.assertContains(response, "€3,000")
        self.assertNotContains(response, "price / months")


class PublicSeoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.estate = Estate.objects.create(
            name="Château SEO",
            slug="chateau-seo",
            estate_type="castle",
            country="FR",
            region="Provence",
            city="Aix",
            description="A beautiful castle estate.",
            capacity=120,
            price_from="7500.00",
            cover_image_url="https://images.example.test/cover.jpg",
            is_published=True,
        )
        Estate.objects.create(
            name="Hidden Estate",
            slug="hidden-estate",
            country="IT",
            region="Tuscany",
            description="Not for public listings.",
            capacity=50,
            price_from="1000.00",
            is_published=False,
        )

    @staticmethod
    def json_ld_objects(response):
        content = response.content.decode()
        objects = []
        for script in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', content, re.S
        ):
            data = json.loads(script)
            if isinstance(data, dict) and "@graph" in data:
                objects.extend(data["@graph"])
            else:
                objects.append(data)
        return objects

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_home_has_canonical_social_and_indexable_metadata(self):
        response = self.client.get(reverse("base:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<html lang="en">')
        self.assertContains(
            response, '<link rel="canonical" href="https://example.test/" />'
        )
        self.assertContains(
            response, '<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1" />'
        )
        self.assertContains(
            response, '<meta property="og:url" content="https://example.test/" />'
        )
        self.assertContains(response, '<meta property="og:type" content="website" />')
        self.assertContains(
            response, '<meta name="twitter:card" content="summary_large_image" />'
        )
        self.assertContains(response, "og-default.jpg")
        self.assertContains(response, "Castle Wedding Estates")

        schema_types = {item.get("@type") for item in self.json_ld_objects(response)}
        self.assertTrue({"Organization", "WebSite", "WebPage"}.issubset(schema_types))

    @override_settings(SITE_URL="https://example.test", NOINDEX=True, DEBUG=False)
    def test_noindex_setting_is_reflected_in_robots_meta(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(response, '<meta name="robots" content="noindex, nofollow" />')

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_public_layout_uses_current_language(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "pt"
        try:
            with translation.override("en"):
                response = self.client.get(reverse("base:home"))
        finally:
            self.client.cookies.pop(settings.LANGUAGE_COOKIE_NAME, None)

        self.assertContains(response, '<html lang="pt">')
        self.assertContains(response, '<meta property="og:locale" content="pt_PT" />')

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_alias_urls_canonicalize_to_preferred_paths(self):
        aliases = {
            "/destination/": "https://example.test/destinations/",
            "/our-approach/": "https://example.test/approach/",
            "/our_approach/": "https://example.test/approach/",
            "/payment-approach/": "https://example.test/approach/",
            "/payments/": "https://example.test/approach/",
            "/rentals/": "https://example.test/cars/",
            "/vehicles/": "https://example.test/cars/",
            "/needs/": "https://example.test/contact/",
            "/inquiry/": "https://example.test/contact/",
            "/enquire/": "https://example.test/contact/",
            "/testimonials/": "https://example.test/reviews/",
            "/2025-results/": "https://example.test/results/",
            "/book-a-call/": "https://example.test/appointment/",
        }
        for alias, canonical in aliases.items():
            with self.subTest(alias=alias):
                response = self.client.get(alias, follow=True)
                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response, f'<link rel="canonical" href="{canonical}" />'
                )

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_query_strings_are_excluded_from_canonical_url(self):
        response = self.client.get(
            reverse("catalog:estates"), {"q": "castle", "country": "FR"}
        )

        self.assertContains(
            response,
            '<link rel="canonical" href="https://example.test/estates/" />',
        )

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_estate_detail_has_product_offer_and_breadcrumb_schema(self):
        response = self.client.get(self.estate.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<meta property="og:type" content="product" />')
        self.assertContains(
            response,
            '<meta property="og:image" content="https://images.example.test/cover.jpg" />',
        )

        schema_by_type = {
            item.get("@type"): item for item in self.json_ld_objects(response)
        }
        product = schema_by_type["Product"]
        self.assertEqual(product["name"], "Château SEO")
        self.assertEqual(product["image"], ["https://images.example.test/cover.jpg"])
        self.assertEqual(product["offers"]["price"], "7500.00")
        self.assertEqual(product["offers"]["priceCurrency"], "EUR")
        self.assertTrue(
            any(
                prop.get("name") == "Capacity" and prop.get("value") == 120
                for prop in product["additionalProperty"]
            )
        )
        breadcrumbs = schema_by_type["BreadcrumbList"]["itemListElement"]
        self.assertEqual(breadcrumbs[-1]["name"], "Château SEO")
        self.assertEqual(
            breadcrumbs[-1]["item"], "https://example.test/estates/chateau-seo/"
        )

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_robots_txt_links_sitemap_when_indexable(self):
        response = self.client.get(reverse("robots_txt"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")
        self.assertContains(response, "User-agent: *")
        self.assertContains(response, "Disallow: /dashboard/")
        self.assertContains(response, "Sitemap: https://example.test/sitemap.xml")
        self.assertNotIn("Disallow: /", response.content.decode().splitlines())

    @override_settings(SITE_URL="https://example.test", NOINDEX=True, DEBUG=False)
    def test_robots_txt_blocks_crawlers_when_noindex(self):
        response = self.client.get(reverse("robots_txt"))

        self.assertContains(response, "Disallow: /")

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_sitemap_includes_public_pages_and_published_estates_only(self):
        response = self.client.get(reverse("sitemap_xml"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/xml; charset=utf-8")
        root = ET.fromstring(response.content)
        locations = {
            node.text
            for node in root.findall(
                f".//{{{self.sitemap_namespace()}}}loc"
            )
        }
        self.assertIn("https://example.test/", locations)
        self.assertIn("https://example.test/destinations/", locations)
        for slug in ("france", "italy", "spain", "germany", "portugal"):
            self.assertIn(f"https://example.test/destinations/{slug}/", locations)
        self.assertIn("https://example.test/estates/", locations)
        self.assertIn("https://example.test/estates/chateau-seo/", locations)
        self.assertNotIn("https://example.test/estates/hidden-estate/", locations)

    @staticmethod
    def sitemap_namespace():
        return "http://www.sitemaps.org/schemas/sitemap/0.9"

    @override_settings(
        GOOGLE_SITE_VERIFICATION="",
        GOOGLE_ANALYTICS_ID="",
        GOOGLE_TAG_MANAGER_ID="",
        GOOGLE_ADS_ID="",
        GOOGLE_ADS_CONVERSION_LABEL="",
    )
    def test_no_tracking_is_emitted_by_default(self):
        response = self.client.get(reverse("base:home"))

        self.assertNotContains(response, "googletagmanager.com")
        self.assertNotContains(response, "google-site-verification")
        self.assertNotContains(response, 'id="cf-consent"')

    @override_settings(
        GOOGLE_SITE_VERIFICATION="verify-token",
        GOOGLE_ANALYTICS_ID="G-TEST",
        GOOGLE_ADS_ID="AW-TEST",
        GOOGLE_ADS_CONVERSION_LABEL="CONVERSION",
    )
    def test_tracking_hooks_are_configurable(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(
            response,
            '<meta name="google-site-verification" content="verify-token" />',
        )
        self.assertContains(response, "googletagmanager.com/gtag/js?id=G-TEST")
        self.assertContains(response, 'gtag("config", "AW-TEST")')
        self.assertContains(response, 'gtag("consent", "default"')
        self.assertContains(response, 'id="cf-consent"')
        self.assertNotContains(response, "AW-TEST/CONVERSION")


@override_settings(
    GOOGLE_ANALYTICS_ID="G-TEST",
    GOOGLE_ADS_ID="AW-TEST",
    GOOGLE_ADS_CONVERSION_LABEL="CONVERSION",
    GOOGLE_ADS_CONVERSION_VALUE="25",
    GOOGLE_ADS_CONVERSION_CURRENCY="eur",
    CONSENT_BANNER=True,
)
class GoogleAdsConversionTests(TestCase):
    def test_consent_default_denies_optional_storage_before_tags(self):
        content = self.client.get(reverse("base:home")).content.decode()

        self.assertIn('ad_storage: "denied"', content)
        self.assertIn('ad_user_data: "denied"', content)
        self.assertIn('ad_personalization: "denied"', content)
        self.assertIn('analytics_storage: "denied"', content)
        self.assertIn("wait_for_update: 500", content)
        self.assertLess(
            content.index('gtag("consent", "default"'),
            content.index("googletagmanager.com/gtag/js"),
        )
        self.assertIn('data-consent="denied"', content)
        self.assertIn('data-consent="granted"', content)

    @override_settings(CONSENT_BANNER=False)
    def test_consent_can_be_granted_by_default_without_a_banner(self):
        content = self.client.get(reverse("base:home")).content.decode()

        self.assertIn('ad_storage: "granted"', content)
        self.assertNotIn('id="cf-consent"', content)

    def test_valid_contact_enquiry_emits_conversion_once(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "form_type": "enquiry",
                "enquiry-full_name": "Alice Example",
                "enquiry-email": "alice@example.com",
                "enquiry-subject": "A question",
                "enquiry-message": "Do you have dates in June?",
            },
            follow=True,
        )

        self.assertContains(response, 'send_to: "AW-TEST/CONVERSION"')
        self.assertContains(response, 'gtag("event", "generate_lead"')
        self.assertContains(response, 'lead_type: "contact_enquiry"')
        self.assertContains(response, "value: 25.00")
        self.assertContains(response, 'currency: "EUR"')

        follow_up = self.client.get(reverse("base:home"))
        self.assertNotContains(follow_up, "AW-TEST/CONVERSION")

    def test_valid_service_request_emits_conversion(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "form_type": "request",
                "request-full_name": "Bob Example",
                "request-email": "bob@example.com",
                "request-phone": "+33 1 00 00 00 00",
                "request-destination": "FR",
                "request-event_type": "wedding",
                "request-event_date": "2027-06-15",
                "request-guest_count": "120",
                "request-budget": "30000",
                "request-needs": "We are looking for a castle in the Loire Valley.",
            },
            follow=True,
        )

        self.assertContains(response, "AW-TEST/CONVERSION")
        self.assertContains(response, 'lead_type: "service_request"')

    def test_valid_appointment_emits_conversion(self):
        response = self.client.post(
            reverse("core:appointment"),
            {
                "full_name": "Cara Example",
                "email": "cara@example.com",
                "phone": "+33 1 00 00 00 00",
                "appointment_type": "video",
                "preferred_date": "2030-06-15",
                "preferred_time": "10:00",
                "guest_count": "120",
                "message": "We are planning a June celebration.",
            },
            follow=True,
        )

        self.assertContains(response, "AW-TEST/CONVERSION")
        self.assertContains(response, 'lead_type: "appointment"')

    def test_invalid_enquiry_never_emits_a_conversion(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "form_type": "enquiry",
                "enquiry-full_name": "Alice Example",
                "enquiry-email": "",
                "enquiry-subject": "",
                "enquiry-message": "Hello",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "AW-TEST/CONVERSION")

        follow_up = self.client.get(reverse("base:home"))
        self.assertNotContains(follow_up, "AW-TEST/CONVERSION")


class CanonicalHostMiddlewareTests(TestCase):
    @override_settings(
        SITE_URL="https://www.example.test",
        DEBUG=False,
        ALLOWED_HOSTS=["example.test", "www.example.test", "testserver"],
    )
    def test_bare_host_redirects_to_canonical_host_and_keeps_path_and_query(self):
        response = self.client.get(
            "/destinations/france/?utm_source=test",
            HTTP_HOST="example.test",
        )

        self.assertEqual(response.status_code, 301)
        self.assertEqual(
            response["Location"],
            "https://www.example.test/destinations/france/?utm_source=test",
        )

    @override_settings(
        SITE_URL="https://www.example.test",
        DEBUG=False,
        ALLOWED_HOSTS=["example.test", "www.example.test", "testserver"],
    )
    def test_canonical_and_unrelated_hosts_are_served_normally(self):
        for host in ("www.example.test", "testserver"):
            with self.subTest(host=host):
                response = self.client.get("/", HTTP_HOST=host)
                self.assertEqual(response.status_code, 200)

    @override_settings(
        SITE_URL="https://example.test",
        DEBUG=False,
        ALLOWED_HOSTS=["example.test", "www.example.test", "testserver"],
    )
    def test_www_redirects_to_bare_host_when_bare_host_is_canonical(self):
        response = self.client.get("/approach/", HTTP_HOST="www.example.test")

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "https://example.test/approach/")


class DestinationPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Estate.objects.create(
            name="French Estate",
            slug="french-estate",
            country="FR",
            region="Loire Valley",
            description="A French estate.",
            capacity=120,
            price_from="7500.00",
            is_published=True,
        )
        Estate.objects.create(
            name="Italian Estate",
            slug="italian-estate",
            country="IT",
            region="Tuscany",
            description="An Italian estate.",
            capacity=90,
            price_from="6500.00",
            is_published=True,
        )

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_each_destination_guide_has_canonical_faq_and_breadcrumb_schema(self):
        for slug in ["france", "italy", "spain", "germany", "portugal"]:
            with self.subTest(slug=slug):
                response = self.client.get(
                    reverse("base:destination-detail", args=[slug])
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response,
                    f'<link rel="canonical" href="https://example.test/destinations/{slug}/" />',
                )
                self.assertContains(response, "faq-item")
                schema_types = {
                    item.get("@type")
                    for item in PublicSeoTests.json_ld_objects(response)
                }
                self.assertIn("FAQPage", schema_types)
                self.assertIn("BreadcrumbList", schema_types)

    def test_destination_guide_lists_only_estates_in_that_country(self):
        response = self.client.get(
            reverse("base:destination-detail", args=["france"])
        )

        self.assertContains(response, "French Estate")
        self.assertNotContains(response, "Italian Estate")

    def test_unknown_destination_returns_404(self):
        response = self.client.get(
            reverse("base:destination-detail", args=["atlantis"])
        )

        self.assertEqual(response.status_code, 404)

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_home_approach_and_contact_include_visible_faq_schema(self):
        for name in ["base:home", "base:approach", "core:contact"]:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "faq-item")
                schema_types = {
                    item.get("@type")
                    for item in PublicSeoTests.json_ld_objects(response)
                }
                self.assertIn("FAQPage", schema_types)

    @override_settings(SITE_URL="https://example.test", NOINDEX=False, DEBUG=False)
    def test_sitemap_includes_destination_guides(self):
        response = self.client.get(reverse("sitemap_xml"))
        root = ET.fromstring(response.content)
        locations = {
            node.text
            for node in root.findall(
                f".//{{{PublicSeoTests.sitemap_namespace()}}}loc"
            )
        }

        for slug in ["france", "italy", "spain", "germany", "portugal"]:
            with self.subTest(slug=slug):
                self.assertIn(
                    f"https://example.test/destinations/{slug}/", locations
                )


class PublicPerformanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.estate = Estate.objects.create(
            name="Performance Estate",
            slug="performance-estate",
            country="FR",
            region="Provence",
            description="Description",
            capacity=100,
            price_from="5000.00",
            is_published=True,
        )
        EstateImage.objects.create(
            estate=cls.estate,
            image_url="https://images.unsplash.com/photo-1",
            alt_text="Performance Estate photo",
        )
        Vehicle.objects.create(
            name="Performance Car",
            daily_price="500.00",
            image_url="https://images.unsplash.com/photo-2",
        )
        Testimonial.objects.create(
            couple_names="Test Couple",
            quote="A wonderful celebration.",
            image_url="https://images.unsplash.com/photo-3",
        )
        cls.staff = get_user_model().objects.create_user(
            username="perfstaff",
            email="perfstaff@example.com",
            password="pass",
            is_staff=True,
        )

    def test_public_pages_use_compiled_tailwind_instead_of_browser_cdn(self):
        for name in ["base:home", "base:destinations", "catalog:estates"]:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "cdn.tailwindcss.com")
                self.assertContains(response, '/static/tailwind.css')
                self.assertContains(response, '/static/app.js')

    def test_hero_is_a_prioritised_webp_image_with_preload(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(response, 'rel="preload" as="image"')
        self.assertContains(response, "images/castle-hero.webp")
        self.assertContains(response, 'fetchpriority="high"')
        self.assertContains(response, 'class="hero-media image-skeleton"')

    def test_public_images_have_shimmer_wrappers(self):
        for name in [
            "base:home",
            "base:destinations",
            "catalog:estates",
            "catalog:estate-detail",
            "catalog:car-rentals",
            "core:reviews",
            "core:results",
        ]:
            with self.subTest(name=name):
                args = (self.estate.slug,) if name == "catalog:estate-detail" else ()
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "image-skeleton")

    @override_settings(SEASONAL_THEME="off")
    def test_brand_images_use_small_webp_assets(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(response, "images/brand/logo-alt.webp")
        self.assertContains(response, "images/brand/icon.webp")
        self.assertNotContains(response, "images/brand/logo-alt.png")
        self.assertNotContains(response, "images/brand/icon.png")

    def test_dashboard_also_uses_compiled_tailwind(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("core:dashboard"))

        self.assertNotContains(response, "cdn.tailwindcss.com")
        self.assertContains(response, '/static/tailwind.css')
        self.assertContains(response, '/static/app.js')


def dashboard_test_routes():
    routes = [
        ("core:dashboard", ()),
        ("core:statistics", ()),
        ("core:user-list", ()),
        ("core:user-create", ()),
        ("core:user-detail", (1,)),
        ("core:user-update", (1,)),
        ("core:user-delete", (1,)),
        ("core:dashboard-detail", ("core.booking", 1)),
        ("core:notifications-mark-read", ()),
        ("core:dashboard-bulk", ("core.booking",)),
        ("core:dashboard-export", ("core.booking",)),
        ("core:dashboard-import", ("core.booking",)),
    ]
    for base in [
        "booking",
        "service-request",
        "contact-inquiry",
        "vehicle-rental",
        "payment-schedule",
        "testimonial",
        "event-record",
        "estate",
        "vehicle",
    ]:
        routes.extend([
            (f"core:{base}-list", ()),
            (f"core:{base}-create", ()),
            (f"core:{base}-update", (1,)),
            (f"core:{base}-delete", (1,)),
        ])
    for base in ["appointment-record"]:
        routes.extend([
            (f"core:{base}-list", ()),
            (f"core:{base}-create", ()),
            (f"core:{base}-update", (1,)),
            (f"core:{base}-delete", (1,)),
        ])
    return routes


class DashboardAccessControlTests(TestCase):
    def test_non_staff_user_cannot_access_any_dashboard_route(self):
        user = get_user_model().objects.create_user(
            username="customer", email="customer@example.com", password="pass"
        )
        self.client.force_login(user)

        for name, args in dashboard_test_routes():
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_redirected_to_login_for_every_dashboard_route(self):
        for name, args in dashboard_test_routes():
            with self.subTest(name=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 302)
                self.assertTrue(
                    response["Location"].startswith(reverse("accounts:login"))
                )

    def test_public_pages_do_not_advertise_dashboard_to_customers(self):
        response = self.client.get(reverse("base:home"))

        self.assertNotContains(response, reverse("core:dashboard"))


class DashboardUserManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.staff = user_model.objects.create_user(
            username="staff", email="staff@example.com", password="pass", is_staff=True
        )
        cls.superuser = user_model.objects.create_superuser(
            username="root", email="root@example.com", password="pass"
        )
        cls.customer = user_model.objects.create_user(
            username="customer", email="customer@example.com", password="pass"
        )

    def test_user_list_uses_the_generic_dashboard_list_template(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("core:user-list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/dashboard_list.html")
        self.assertTemplateUsed(response, "core/dashboard_list_results.html")
        self.assertEqual(response.context["total_count"], 3)
        self.assertEqual(response.context["model_key"], "accounts.user")
        self.assertContains(response, 'id="dashboardFilterForm"')
        self.assertContains(response, 'id="dashboardResults"')
        self.assertContains(response, self.customer.email)
        self.assertContains(response, self.superuser.email)
        self.assertContains(response, reverse("core:user-list"))

    def test_user_list_hides_data_transfer_and_bulk_controls(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("core:user-list"))

        self.assertEqual(response.context["import_url"], "")
        self.assertEqual(response.context["export_url"], "")
        self.assertEqual(response.context["bulk_action_url"], "")
        self.assertNotContains(response, reverse("core:dashboard-import", args=["accounts.user"]))
        self.assertNotContains(response, 'id="bulkActionApply"')
        self.assertNotContains(response, 'name="selected_ids"')

    def test_staff_sees_details_but_not_create_edit_or_delete_controls(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("core:user-list"))

        self.assertContains(response, reverse("core:user-detail", args=[self.customer.pk]))
        self.assertNotContains(response, reverse("core:user-create"))
        self.assertNotContains(response, reverse("core:user-update", args=[self.customer.pk]))
        self.assertNotContains(response, reverse("core:user-delete", args=[self.customer.pk]))

    def test_superuser_sees_all_user_controls(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("core:user-list"))

        self.assertContains(response, reverse("core:user-create"))
        self.assertContains(response, reverse("core:user-update", args=[self.customer.pk]))
        self.assertContains(response, reverse("core:user-delete", args=[self.customer.pk]))

    def test_user_detail_does_not_expose_password_hash(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("core:user-detail", args=[self.customer.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.customer.email)
        self.assertNotContains(response, self.customer.password)
        self.assertNotContains(response, reverse("core:user-update", args=[self.customer.pk]))

    def test_non_superuser_staff_cannot_edit_or_delete_users(self):
        self.client.force_login(self.staff)
        for name in ["core:user-update", "core:user-delete"]:
            with self.subTest(name=name):
                url = reverse(name, args=[self.customer.pk])
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_superuser_can_update_user_flags(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("core:user-update", args=[self.customer.pk]),
            {
                "email": self.customer.email,
                "first_name": "Updated",
                "last_name": "Customer",
                "phone": "123",
                "is_staff": "on",
            },
        )

        self.assertRedirects(response, reverse("core:user-list"))
        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_staff)
        self.assertFalse(self.customer.is_superuser)
        self.assertEqual(self.customer.first_name, "Updated")

    def test_superuser_can_delete_user(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("core:user-delete", args=[self.customer.pk])
        )

        self.assertRedirects(response, reverse("core:user-list"))
        self.assertFalse(get_user_model().objects.filter(pk=self.customer.pk).exists())

    def test_superuser_cannot_delete_own_account(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("core:user-delete", args=[self.superuser.pk])
        )

        self.assertRedirects(response, reverse("core:user-list"))
        self.assertTrue(get_user_model().objects.filter(pk=self.superuser.pk).exists())

    def test_dashboard_tile_links_to_user_list(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("core:dashboard"))

        self.assertContains(response, reverse("core:user-list"))

    def test_non_superuser_staff_cannot_create_users(self):
        self.client.force_login(self.staff)
        create_url = reverse("core:user-create")

        self.assertEqual(self.client.get(create_url).status_code, 403)
        self.assertEqual(self.client.post(create_url, {}).status_code, 403)

    def test_superuser_can_create_user_with_staff_and_superuser_flags(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("core:user-create"),
            {
                "email": "new.user@example.com",
                "first_name": "New",
                "last_name": "User",
                "phone": "+33 0 11 22 33 44",
                "password1": "ComplexPass123!",
                "password2": "ComplexPass123!",
                "is_staff": "on",
                "is_superuser": "on",
            },
        )

        self.assertRedirects(response, reverse("core:user-list"))
        created = get_user_model().objects.get(email="new.user@example.com")
        self.assertEqual(created.username, "new.user@example.com")
        self.assertEqual(created.get_full_name(), "New User")
        self.assertTrue(created.is_staff)
        self.assertTrue(created.is_superuser)
        self.assertTrue(created.check_password("ComplexPass123!"))
        self.assertNotIn("ComplexPass123!", created.password)

    def test_superuser_flag_always_enables_staff_access(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("core:user-create"),
            {
                "email": "admin2@example.com",
                "password1": "ComplexPass123!",
                "password2": "ComplexPass123!",
                "is_superuser": "on",
            },
        )

        self.assertRedirects(response, reverse("core:user-list"))
        created = get_user_model().objects.get(email="admin2@example.com")
        self.assertTrue(created.is_staff)
        self.assertTrue(created.is_superuser)

    def test_duplicate_email_is_rejected(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("core:user-create"),
            {
                "email": "customer@example.com",
                "password1": "ComplexPass123!",
                "password2": "ComplexPass123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account with this email already exists.")
        self.assertEqual(get_user_model().objects.filter(email="customer@example.com").count(), 1)


class SeasonalThemeTests(TestCase):
    def test_christmas_window_includes_december_and_epiphany(self):
        self.assertEqual(seasons.season_for_date(date(2026, 12, 1)), seasons.CHRISTMAS)
        self.assertEqual(seasons.season_for_date(date(2026, 12, 24)), seasons.CHRISTMAS)
        self.assertEqual(seasons.season_for_date(date(2027, 1, 6)), seasons.CHRISTMAS)
        self.assertEqual(seasons.season_for_date(date(2027, 1, 7)), "")

    def test_easter_algorithm_matches_known_dates(self):
        self.assertEqual(seasons.easter_sunday(2024), date(2024, 3, 31))
        self.assertEqual(seasons.easter_sunday(2025), date(2025, 4, 20))
        self.assertEqual(seasons.easter_sunday(2026), date(2026, 4, 5))

    def test_easter_window_runs_from_palm_sunday_to_easter_monday(self):
        self.assertEqual(seasons.season_for_date(date(2026, 3, 28)), "")
        self.assertEqual(seasons.season_for_date(date(2026, 3, 29)), seasons.EASTER)
        self.assertEqual(seasons.season_for_date(date(2026, 4, 5)), seasons.EASTER)
        self.assertEqual(seasons.season_for_date(date(2026, 4, 6)), seasons.EASTER)
        self.assertEqual(seasons.season_for_date(date(2026, 4, 7)), "")

    def test_summer_is_not_seasonal(self):
        self.assertEqual(seasons.season_for_date(date(2026, 7, 15)), "")

    @override_settings(SEASONAL_THEME="auto")
    def test_auto_mode_infers_the_season_from_the_date(self):
        self.assertEqual(
            seasons.current_season(date(2026, 12, 24)), seasons.CHRISTMAS
        )
        self.assertEqual(
            seasons.current_season(date(2026, 4, 3)), seasons.EASTER
        )
        self.assertEqual(seasons.current_season(date(2026, 7, 15)), "")

    @override_settings(SEASONAL_THEME="easter")
    def test_override_can_force_a_theme(self):
        self.assertEqual(seasons.current_season(), seasons.EASTER)

    @override_settings(SEASONAL_THEME="off")
    def test_override_can_disable_seasonal_styling(self):
        self.assertEqual(seasons.current_season(), "")

    @override_settings(SEASONAL_THEME="christmas")
    def test_christmas_theme_uses_seasonal_brand_artwork_and_page_class(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(response, "season season-christmas")
        self.assertContains(response, "images/brand/logo-santa-hat-alt.webp")
        self.assertContains(response, "images/brand/icon-santa-hat.webp")
        self.assertContains(response, "season-decor--christmas")
        self.assertContains(response, "season-nav-accent")
        self.assertContains(response, "season-baubles")

    @override_settings(SEASONAL_THEME="easter")
    def test_easter_theme_uses_seasonal_brand_artwork_and_page_class(self):
        response = self.client.get(reverse("base:home"))

        self.assertContains(response, "season season-easter")
        self.assertContains(response, "images/brand/logo-easter-eggs-alt.webp")
        self.assertContains(response, "images/brand/icon-easter-eggs.webp")
        self.assertContains(response, "season-decor--easter")
        self.assertNotContains(response, "season-nav-accent")
        self.assertNotContains(response, "season-baubles")

    @override_settings(SEASONAL_THEME="off")
    def test_disabled_theme_renders_no_seasonal_markup(self):
        response = self.client.get(reverse("base:home"))

        self.assertNotContains(response, "season-christmas")
        self.assertNotContains(response, "season-easter")
        self.assertNotContains(response, "season-decor")
        self.assertNotContains(response, "season-nav-accent")
        self.assertNotContains(response, "season-baubles")
        self.assertContains(response, "images/brand/logo-alt.webp")
        self.assertContains(response, "images/brand/icon.webp")
        self.assertNotContains(response, "logo-santa-hat")
        self.assertNotContains(response, "logo-easter-eggs")
        self.assertNotContains(response, "icon-santa-hat")
        self.assertNotContains(response, "icon-easter-eggs")
