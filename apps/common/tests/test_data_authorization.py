import pytest
from rest_framework import serializers

from apps.common.serializers import DataAuthorizationField


class Sample(serializers.Serializer):
    data_authorization = DataAuthorizationField()


def test_a_confirmed_authorization_is_valid():
    assert Sample(data={"data_authorization": True}).is_valid()


@pytest.mark.parametrize("body", [{}, {"data_authorization": False}, {"data_authorization": None}])
def test_the_authorization_must_be_confirmed(body):
    sample = Sample(data=body)

    assert not sample.is_valid()
    assert "data_authorization" in sample.errors


def test_the_authorization_is_never_returned():
    assert Sample({"data_authorization": True}).data == {}
