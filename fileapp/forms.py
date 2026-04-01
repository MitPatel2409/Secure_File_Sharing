from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)


class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultiFileInput(attrs={'multiple': True}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        clean_single_file = super().clean
        if isinstance(data, (list, tuple)):
            if not data:
                raise ValidationError("Please choose at least one file to upload.")
            return [clean_single_file(item, initial) for item in data]

        return [clean_single_file(data, initial)]
    
class FileUploadForm(forms.Form):
    ALLOWED_EXTENSIONS = ['txt', 'pdf', 'docx', 'jpg', 'png', 'zip']

    files = MultipleFileField(
        help_text="Allowed file types: txt, pdf, docx, jpg, png, zip"
    )

    def clean_files(self):
        uploaded_files = self.cleaned_data.get('files', [])
        if not uploaded_files:
            raise ValidationError("Please choose at least one file to upload.")

        extension_validator = FileExtensionValidator(
            allowed_extensions=self.ALLOWED_EXTENSIONS
        )

        for uploaded_file in uploaded_files:
            extension_validator(uploaded_file)

        return uploaded_files

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

class FileShareForm(forms.Form):
    username = forms.CharField(max_length=150, help_text="Enter the username to share with")