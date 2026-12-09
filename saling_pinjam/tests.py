from datetime import date, timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from saling_pinjam.models import BorrowItem, BorrowRequest


class SalingPinjamTwoWayHandoverTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='pemilik', password='password123')
        self.borrower = User.objects.create_user(username='peminjam', password='password123')
        self.stranger = User.objects.create_user(username='orang_luar', password='password123')

        self.item = BorrowItem.objects.create(
            owner=self.owner,
            name='Kamera Mirrorless Sony A6000',
            description='Kamera mulus untuk dokumentasi acara kampus.',
            category='ELECTRONICS',
            condition='LIKE_NEW',
            max_duration_days=5,
            deposit_fee=50000,
            pickup_location='Kantin Pacil UI',
            status=BorrowItem.Status.AVAILABLE,
        )

        self.client_owner = APIClient()
        self.client_owner.force_authenticate(user=self.owner)

        self.client_borrower = APIClient()
        self.client_borrower.force_authenticate(user=self.borrower)

        self.client_stranger = APIClient()
        self.client_stranger.force_authenticate(user=self.stranger)

    def test_item_list_and_detail_api(self):
        resp = self.client_borrower.get('/saling-pinjam/api/items/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data['data']), 1)

        resp_detail = self.client_borrower.get(f'/saling-pinjam/api/items/{self.item.id}/')
        self.assertEqual(resp_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_detail.data['data']['name'], 'Kamera Mirrorless Sony A6000')

    def test_borrow_request_lifecycle_and_two_way_handover(self):
        # 1. Borrower mengajukan pinjaman
        start = date.today()
        end = start + timedelta(days=3)
        payload = {
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
            'notes': 'Butuh untuk meliput dies natalis.',
        }
        resp_req = self.client_borrower.post(f'/saling-pinjam/api/items/{self.item.id}/request/', payload, format='json')
        self.assertEqual(resp_req.status_code, status.HTTP_201_CREATED)
        request_id = resp_req.data['data']['id']

        # 2. Owner menyetujui pengajuan (APPROVED)
        resp_approve = self.client_owner.post(
            f'/saling-pinjam/api/requests/{request_id}/status/',
            {'status': 'APPROVED'},
            format='json'
        )
        self.assertEqual(resp_approve.status_code, status.HTTP_200_OK)

        borrow_req = BorrowRequest.objects.get(id=request_id)
        self.assertEqual(borrow_req.status, BorrowRequest.Status.APPROVED)

        # 3. Orang luar mencoba konfirmasi serah-terima -> 403 Forbidden
        resp_stranger = self.client_stranger.post(
            f'/saling-pinjam/api/requests/{request_id}/confirm-handover/',
            format='json'
        )
        self.assertEqual(resp_stranger.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Owner konfirmasi serah barang
        resp_owner_handover = self.client_owner.post(
            f'/saling-pinjam/api/requests/{request_id}/confirm-handover/',
            format='json'
        )
        self.assertEqual(resp_owner_handover.status_code, status.HTTP_200_OK)
        borrow_req.refresh_from_db()
        self.assertTrue(borrow_req.owner_handover_confirmed)
        self.assertFalse(borrow_req.borrower_handover_confirmed)
        # Status masih APPROVED karena baru satu pihak
        self.assertEqual(borrow_req.status, BorrowRequest.Status.APPROVED)

        # 5. Borrower konfirmasi terima barang -> status berubah ONGOING & item jadi BORROWED
        resp_borrower_handover = self.client_borrower.post(
            f'/saling-pinjam/api/requests/{request_id}/confirm-handover/',
            format='json'
        )
        self.assertEqual(resp_borrower_handover.status_code, status.HTTP_200_OK)
        borrow_req.refresh_from_db()
        self.item.refresh_from_db()
        self.assertTrue(borrow_req.handover_ready)
        self.assertEqual(borrow_req.status, BorrowRequest.Status.ONGOING)
        self.assertEqual(self.item.status, BorrowItem.Status.BORROWED)

        # 6. Konfirmasi pengembalian dua arah (Return)
        # Borrower konfirmasi mengembalikan barang
        resp_borrower_return = self.client_borrower.post(
            f'/saling-pinjam/api/requests/{request_id}/confirm-return/',
            format='json'
        )
        self.assertEqual(resp_borrower_return.status_code, status.HTTP_200_OK)
        borrow_req.refresh_from_db()
        self.assertTrue(borrow_req.borrower_return_confirmed)
        self.assertFalse(borrow_req.owner_return_confirmed)
        self.assertEqual(borrow_req.status, BorrowRequest.Status.ONGOING)

        # Owner konfirmasi barang diterima kembali -> status jadi RETURNED & item jadi AVAILABLE
        resp_owner_return = self.client_owner.post(
            f'/saling-pinjam/api/requests/{request_id}/confirm-return/',
            format='json'
        )
        self.assertEqual(resp_owner_return.status_code, status.HTTP_200_OK)
        borrow_req.refresh_from_db()
        self.item.refresh_from_db()
        self.assertTrue(borrow_req.return_ready)
        self.assertEqual(borrow_req.status, BorrowRequest.Status.RETURNED)
        self.assertEqual(self.item.status, BorrowItem.Status.AVAILABLE)
        self.assertIsNotNone(borrow_req.actual_return_date)

    def test_cannot_borrow_own_item(self):
        resp = self.client_owner.post(
            f'/saling-pinjam/api/items/{self.item.id}/request/',
            {
                'start_date': date.today().isoformat(),
                'end_date': (date.today() + timedelta(days=1)).isoformat(),
            },
            format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_item_list_marks_items_unavailable_on_selected_date(self):
        booked = BorrowItem.objects.create(
            owner=self.owner,
            name='Tripod',
            description='Tripod kamera',
            status=BorrowItem.Status.AVAILABLE,
        )
        selected = date.today() + timedelta(days=2)
        BorrowRequest.objects.create(
            item=booked,
            borrower=self.borrower,
            start_date=selected,
            end_date=selected + timedelta(days=1),
            status=BorrowRequest.Status.APPROVED,
        )

        response = self.client_stranger.get(
            '/saling-pinjam/api/items/',
            {'date': selected.isoformat()},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        items = {item['id']: item for item in response.data['data']}
        self.assertFalse(items[str(booked.id)]['is_available_on_selected_date'])
        self.assertTrue(items[str(self.item.id)]['is_available_on_selected_date'])

    def test_item_detail_returns_end_dates_before_next_booking(self):
        start = date.today() + timedelta(days=1)
        BorrowRequest.objects.create(
            item=self.item,
            borrower=self.borrower,
            start_date=start + timedelta(days=3),
            end_date=start + timedelta(days=4),
            status=BorrowRequest.Status.APPROVED,
        )

        response = self.client_stranger.get(
            f'/saling-pinjam/api/items/{self.item.id}/',
            {'start_date': start.isoformat()},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        options = response.data['data']['end_date_options']
        self.assertEqual(
            [option['value'] for option in options],
            [
                start.isoformat(),
                (start + timedelta(days=1)).isoformat(),
                (start + timedelta(days=2)).isoformat(),
            ],
        )

    def test_item_cannot_be_deleted_while_approved_or_ongoing(self):
        BorrowRequest.objects.create(
            item=self.item,
            borrower=self.borrower,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
            status=BorrowRequest.Status.APPROVED,
        )

        response = self.client_owner.post(
            f'/saling-pinjam/api/items/{self.item.id}/delete/',
            {},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(BorrowItem.objects.filter(id=self.item.id).exists())

    def test_borrower_cannot_create_duplicate_active_request_for_item(self):
        payload = {
            'start_date': date.today().isoformat(),
            'end_date': (date.today() + timedelta(days=1)).isoformat(),
        }

        first = self.client_borrower.post(
            f'/saling-pinjam/api/items/{self.item.id}/request/',
            payload,
            format='json',
        )
        second = self.client_borrower.post(
            f'/saling-pinjam/api/items/{self.item.id}/request/',
            payload,
            format='json',
        )

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(BorrowRequest.objects.filter(item=self.item).count(), 1)
