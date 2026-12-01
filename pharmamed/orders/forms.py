from django import forms
from .models import Address,RefundRequest

class AddressForm(forms.ModelForm):
    class Meta:
        model= Address
        exclude =['user']



class RefundRequestForm(forms.ModelForm):

    class Meta:
        model = RefundRequest
        fields = ['reason']

        widgets = {
            'reason': forms.Textarea(attrs={
                'class': 'w-full border border-gray-300 rounded-lg p-3 focus:ring-2 focus:ring-blue-500 focus:outline-none',
                'placeholder': 'Please explain why you want a refund...',
                'rows': 4
            })
        }