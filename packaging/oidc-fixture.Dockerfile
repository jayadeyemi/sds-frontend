FROM docker.io/library/python:3.12.11-alpine3.22@sha256:5e511b0e940def74dd23389510300c76017ca9bbc92484c40cff0951adf32245

LABEL io.openstack-hub.sds.deployable="false" \
      io.openstack-hub.sds.purpose="ephemeral OIDC HTTPS fixture only"
