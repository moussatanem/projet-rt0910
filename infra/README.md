# Reinstallation de la plateforme avec Ansible

Prerequis : trois VM Ubuntu 24.04 avec leur adresse IP, l'utilisateur `moussa` (sudo)
et la cle SSH du poste qui lance Ansible.

```bash
cd infra
cp vault.yml.exemple group_vars/all/vault.yml   # puis y mettre les vrais mots de passe
ansible-vault encrypt group_vars/all/vault.yml
ansible-playbook site.yml --ask-vault-pass
```

Puis, depuis le poste de developpement : `git push vm1 main`.
