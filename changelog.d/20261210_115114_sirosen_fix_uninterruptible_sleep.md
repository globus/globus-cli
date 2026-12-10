### Bugfixes

* On Windows, ensure that local server login flows can be cancelled with Ctrl+C.
  On certain Python versions, the primitives used are uninterruptible, and the
  login flow implementation now works around that limitation.
