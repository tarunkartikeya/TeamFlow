from rest_framework import serializers
from .models import Membership, Role, Invitation
from apps.accounts.serializers import UserSerializer
from django.contrib.auth import get_user_model

User = get_user_model()

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ('id', 'name', 'description')

class MembershipSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    role_id = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(), source='role', write_only=True
    )

    class Meta:
        model = Membership
        fields = ('id', 'organization', 'user', 'role', 'role_name', 'role_id', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('id', 'organization', 'created_at', 'updated_at')

class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role_name = serializers.ChoiceField(choices=[Role.ORGANIZATION_ADMIN, Role.MEMBER])

class InvitationSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.name', read_only=True)
    invited_by_email = serializers.EmailField(source='invited_by.email', read_only=True)

    class Meta:
        model = Invitation
        fields = ('id', 'organization', 'email', 'role', 'role_name', 'status', 'invited_by_email', 'token', 'expires_at', 'created_at')
        read_only_fields = ('id', 'token', 'status', 'expires_at', 'created_at')
