### Bugfixes

* Fixed revocation of tokens on `globus logout`. Previously, `logout` would
  delete tokens from local storage but would use the wrong credentials for
  revocation, meaning that tokens were not revoked.
