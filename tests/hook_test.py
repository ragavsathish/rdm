import logging
import os
import subprocess

from git import Repo


def init_test_repo(directory):
    repo = Repo.init(directory)
    os.chdir(directory)

    logging.basicConfig()
    logging.root.setLevel(logging.INFO)
    type(repo.git).GIT_PYTHON_TRACE = 'full'

    subprocess.check_call(['git', 'config', 'user.email', 'test@innolitics.com'])
    subprocess.check_call(['git', 'config', 'user.name', 'Tester Bot'])

    file_path = os.path.join(directory, 'initial-commit.txt')
    subprocess.check_call(['touch', file_path])
    repo.git.add('--all')
    repo.git.commit('-m', 'initial commit', '--no-verify')
    subprocess.check_call(['rdm', 'hooks'])
    return repo


def show_commit_message():
    return str(subprocess.check_output(
        ['git', 'show', '-s', '--format=%B'],
    ), 'utf-8')


def test_relevant_commit_gets_backlog_rdm_block(tmpdir):
    repo = init_test_repo(str(tmpdir))
    repo.git.checkout('-b', 'feature-work')

    file_path = os.path.join(str(tmpdir), 'src', 'feature.ts')
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'w') as f:
        f.write('allure.story("HHLLM-001");\nallure.tag("HHLLM-001:#1");\n')

    repo.git.add('--all')
    repo.git.commit('-m', 'Implement safety gate')

    message = show_commit_message()
    assert message.startswith("Implement safety gate\n\n")
    assert "Backlog-RDM:" in message
    assert "Contract: backlog-rdm-commit-intent/v1" in message
    assert "HHLLM-001" in message
    assert "HHLLM-001:#1" in message
    assert "src/feature.ts" in message


def test_irrelevant_commit_does_not_require_backlog_rdm_block(tmpdir):
    repo = init_test_repo(str(tmpdir))
    repo.git.checkout('-b', 'readme-work')

    file_path = os.path.join(str(tmpdir), 'README.md')
    with open(file_path, 'w') as f:
        f.write('# Readme\n')

    repo.git.add('--all')
    repo.git.commit('-m', 'Update readme')

    assert show_commit_message() == "Update readme\n\n"


def test_existing_stale_backlog_rdm_block_is_replaced(tmpdir):
    repo = init_test_repo(str(tmpdir))
    repo.git.checkout('-b', 'feature-work')

    file_path = os.path.join(str(tmpdir), 'src', 'feature.ts')
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'w') as f:
        f.write('allure.story("HHLLM-002");\nallure.tag("HHLLM-002:#1");\n')

    repo.git.add('--all')
    repo.git.commit(
        '-m',
        'Implement safety gate\n\nBacklog-RDM:\n  Contract: backlog-rdm-commit-intent/v1\n  Tasks:\n    HHLLM-999',
    )

    message = show_commit_message()
    assert "HHLLM-002" in message
    assert "HHLLM-002:#1" in message
    assert "HHLLM-999" not in message
