FROM nginx@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce

# Targeted Alpine security remediation.
RUN apk add --no-cache --upgrade \
    busybox=1.37.0-r35 \
    busybox-binsh=1.37.0-r35 \
    ssl_client=1.37.0-r35 \
    zlib=1.4-r0


COPY --chown=nginx:nginx dist/ /srv/customer-ui/
COPY --chown=nginx:nginx deployment/nginx.conf /etc/nginx/nginx.conf

USER nginx

EXPOSE 8443

ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
