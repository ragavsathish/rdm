import os

import pytest

from rdm.project_management.github import (
    build_pm_issue,
    extract_satisfies_issue_numbers,
    extract_issue_numbers_from_commit_message,
    pm_issue_type,
    GitHubIssueBackend,
)


@pytest.fixture(scope='session')
def github_token():
    token = os.environ.get('GH_API_TOKEN', '')
    if not token:
        pytest.skip(
            'GH_API_TOKEN environment variable must be defined to test github backend'
        )
    return token


def test_extract_issue_numbers_from_commit_message():
    assert extract_issue_numbers_from_commit_message('''
        Some brief description w/ a 123

        - Stuff 55
        - Other Things
        - #45

        Issue #23

        Issues #45 #43
    ''') == ['45', '23', '45', '43']


class FakeLabel:
    def __init__(self, name):
        self.name = name


class FakeIssue:
    def __init__(
        self,
        number=238,
        title='Cooling recommendation',
        body='Satisfies #124 and https://github.com/scope-impact/halla/issues/125',
        labels=None,
        state='open',
        url='https://github.com/scope-impact/halla/issues/238',
        milestone=None,
    ):
        self.number = number
        self.title = title
        self.body = body
        self.labels = labels or [FakeLabel('type:feature')]
        self.state = state
        self.html_url = url
        self.milestone = milestone
        self.pull_request = None


def test_pm_issue_type_from_labels():
    assert pm_issue_type([FakeLabel('type:user-requirement')]) == 'user-requirement'
    assert pm_issue_type([FakeLabel('type:feature')]) == 'feature'
    assert pm_issue_type([FakeLabel('bug')]) is None


def test_extract_satisfies_issue_numbers():
    assert extract_satisfies_issue_numbers('''
        Context line #999
        Satisfies: #124, #125
        Also satisfies https://github.com/scope-impact/halla/issues/126
    ''') == ['124', '125', '126']


def test_extract_satisfies_issue_numbers_from_issue_form_section():
    assert extract_satisfies_issue_numbers('''
### Capability

Recommend cooling interventions for selected dates. See #999 for discussion.

### Satisfies

#124
https://github.com/scope-impact/halla/issues/125

### Scope

Do not parse unrelated #777 outside the satisfies section.
    ''') == ['124', '125']


def test_build_pm_issue_preserves_github_issue_identity():
    issue = FakeIssue()

    record = build_pm_issue({'pm_issue_prefix': 'HH'}, issue)

    assert record['id'] == '238'
    assert record['issue_ref'] == '#238'
    assert record['project_issue_id'] == 'HH-238'
    assert record['pm_type'] == 'feature'
    assert record['satisfies'] == ['124', '125']
    assert record['url'] == 'https://github.com/scope-impact/halla/issues/238'


def test_intialise_backend(github_token):
    GitHubIssueBackend({'repository': 'python/exceptiongroups'})


def test_pull(github_token):
    # Using an archived repo to avoid frequent changes in results
    backend = GitHubIssueBackend({'repository': 'python/exceptiongroups'})
    pulls = backend.pull()

    assert sorted(pulls.keys()) == ['change_requests', 'changes', 'pm_issues']
    assert len(pulls['change_requests']) == 14
    assert len(pulls['changes']) == 14
    assert pulls['change_requests'][0]['id'] == '3'
    assert pulls['change_requests'][1]['id'] == '4'
    assert pulls['change_requests'][2]['id'] == '6'
    assert pulls['change_requests'][12]['id'] == '24'
    assert pulls['change_requests'][13]['id'] == '27'
    assert pulls['changes'][0]['id'] == '5'
    assert pulls['changes'][1]['id'] == '8'
    assert pulls['changes'][2]['id'] == '13'
    assert pulls['changes'][12]['id'] == '30'
    assert pulls['changes'][13]['id'] == '32'
    change_13 = pulls['changes'][13]
    assert sorted(change_13.keys()) == [
        'approvals',
        'authors',
        'content',
        'id',
        'url',
    ]
    assert change_13['approvals'] == []
    assert change_13['content'] == ''
    assert change_13['authors'][0] == {
        'name': 'Irit Katriel',
        'id': '1055913',
    }
