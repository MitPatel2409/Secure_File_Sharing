import os
import shutil
import tempfile

from cryptography.fernet import Fernet
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import File, FileShare


class FileAppFlowTests(TestCase):
	def setUp(self):
		self.temp_media_root = tempfile.mkdtemp()
		self.media_override = override_settings(MEDIA_ROOT=self.temp_media_root)
		self.media_override.enable()

		os.environ['FERNET_KEY'] = Fernet.generate_key().decode()

		self.owner = User.objects.create_user(username='owner', password='pass12345')
		self.recipient = User.objects.create_user(username='recipient', password='pass12345')
		self.client.login(username='owner', password='pass12345')

	def tearDown(self):
		self.media_override.disable()
		shutil.rmtree(self.temp_media_root, ignore_errors=True)

	def _upload(self, name='notes.txt', content=b'hello world'):
		self.client.post(
			reverse('upload_file'),
			{'files': SimpleUploadedFile(name, content)},
			follow=True,
		)
		return File.objects.get(user=self.owner, filename=name)

	def test_upload_rejects_disallowed_extension(self):
		response = self.client.post(
			reverse('upload_file'),
			{'files': SimpleUploadedFile('malware.exe', b'bad')},
		)

		self.assertEqual(response.status_code, 200)
		self.assertTemplateUsed(response, 'upload_file.html')
		self.assertEqual(File.objects.count(), 0)

	def test_upload_encrypts_and_download_decrypts(self):
		original_data = b'secret content'
		file_obj = self._upload(content=original_data)

		file_path = os.path.join(settings.MEDIA_ROOT, str(file_obj.file))
		with open(file_path, 'rb') as encrypted_file:
			self.assertNotEqual(encrypted_file.read(), original_data)

		response = self.client.get(reverse('download_file', args=[file_obj.id]))
		self.assertEqual(response.status_code, 200)
		self.assertEqual(b''.join(response.streaming_content), original_data)

	def test_share_anyway_does_not_create_duplicate_share(self):
		file_obj = self._upload()

		self.client.post(
			reverse('share_file', args=[file_obj.id]),
			{'username': self.recipient.username},
			follow=True,
		)
		first_share = FileShare.objects.get(file=file_obj, shared_with=self.recipient)

		duplicate_attempt = self.client.post(
			reverse('share_file', args=[file_obj.id]),
			{'username': self.recipient.username},
		)
		self.assertEqual(duplicate_attempt.status_code, 200)
		self.assertEqual(FileShare.objects.filter(file=file_obj, shared_with=self.recipient).count(), 1)

		self.client.post(
			reverse('share_file', args=[file_obj.id]),
			{'username': self.recipient.username, 'force_share': 'true'},
			follow=True,
		)

		shares = FileShare.objects.filter(file=file_obj, shared_with=self.recipient)
		self.assertEqual(shares.count(), 1)
		self.assertEqual(shares.first().id, first_share.id)

	def test_delete_file_removes_file_and_share_records(self):
		file_obj = self._upload()
		FileShare.objects.create(file=file_obj, shared_by=self.owner, shared_with=self.recipient)
		file_path = os.path.join(settings.MEDIA_ROOT, str(file_obj.file))

		response = self.client.post(reverse('delete_file', args=[file_obj.id]), follow=True)

		self.assertEqual(response.status_code, 200)
		self.assertFalse(File.objects.filter(id=file_obj.id).exists())
		self.assertFalse(FileShare.objects.filter(file_id=file_obj.id).exists())
		self.assertFalse(os.path.exists(file_path))
