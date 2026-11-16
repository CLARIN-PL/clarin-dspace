# CLARIN-PL Shibboleth SP

This directory contains the non-secret production configuration for the
CLARIN-PL Shibboleth Service Provider. The configuration was adapted from the
2025 server backup and updated for DSpace 7 and the maintained CLARIN Discovery
Service.

The private key and certificate are never stored in Git. Compose reads their
paths from `SHIBBOLETH_KEY_PATH` and `SHIBBOLETH_CERT_PATH`, mounts them
read-only, and the container copies them to files owned by the Shibboleth daemon
with restricted permissions.

The historical entity ID is intentionally preserved:

`http://www.clarin-pl.eu/shibboleth`

Changing it requires coordination with the CLARIN Service Provider Federation.
For a production URL such as `https://clarin-pl.eu`, the relevant endpoints
are:

- metadata: `https://clarin-pl.eu/shibboleth/Shibboleth.sso/Metadata`
- ACS: `https://clarin-pl.eu/shibboleth/Shibboleth.sso/SAML2/POST`
- login initiator: `https://clarin-pl.eu/shibboleth/Shibboleth.sso/Login`

For HTTPS production deployments set:

- `SHIBBOLETH_HANDLER_SSL=true`
- `SHIBBOLETH_COOKIE_PROPS=; path=/; HttpOnly; secure; SameSite=None`
- `SHIBBOLETH_SERVER_NAME` to the public host and its external HTTPS port
  (`clarin-pl.eu:443` when TLS terminates at an upstream reverse proxy)

The local HTTP profile uses `handlerSSL=false` and a non-Secure cookie so the
redirect chain can be inspected, but an institutional login can only complete
when the public callback URLs are registered by the federation.

## Backend replacement and cached DNS

Keep `disablereuse=On` on the Apache `/server` ProxyPass rule. With connection
reuse enabled, Apache caches the backend IP for each worker's lifetime. Docker
can reassign that IP to the gateway after a deployment, looping authenticated
requests through mod_shib and triggering `Attempt to spoof header
(Shib-Cookie-Name) was detected`. Do not disable spoof checking to hide this
failure. See the [Apache proxy documentation](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html).

After changing the mounted vhost, run `apache2ctl configtest` and then
`apache2ctl graceful` in the Shibboleth container. This reloads Apache without
restarting shibd or clearing its in-memory sessions. Check the backend route,
public metadata, and login redirect; a successful discovery redirect alone
does not verify the authenticated return from an institution.
