# Frontend security compatibility

The packaging candidate keeps the Omeka and SDS application code unchanged.
It refreshes only the Composer-managed dependencies of the existing OIDC module
and validates them against PHP 8.2.33. The selected dependency tree uses
`facile-it/php-openid-client` 1.0.0, `facile-it/php-jose-verifier` 1.0.0, and
`web-token/jwt-library` 4.1.7. The abandoned `fgrosse/phpasn1` package and the
superseded modular JWT packages are absent.

The container tests use temporary HTTPS identity-provider fixtures. They cover
discovery, authorization redirect construction, token exchange, JWKS retrieval,
and user-info requests in both same-host and separate-host endpoint layouts.
They also verify certificate validation, issuer matching, credential stripping
on cross-origin redirects, and rejection of Digest authentication. These tests
do not select or authorize a production identity provider. Production endpoint,
certificate, issuer, and egress authorization remain deployment prerequisites.

The XML compatibility fixture covers DOM, SimpleXML, namespaces, XMLReader,
XMLWriter, spreadsheet XML, malformed input, and external-entity rejection. PHP
loads the image's pinned libxml2 2.15.3 for those paths. A compatibility failure
blocks the candidate; it must not be bypassed by falling back to a vulnerable
library or by suppressing scanner evidence.

PHP embeds its build date in the executable and Apache module. All candidate
build entry points therefore derive `SOURCE_DATE_EPOCH` from the selected Git
commit and expose it to the compiler. Release evidence compares two independent
no-cache OCI builds and rejects the candidate unless their manifest digests are
identical.
