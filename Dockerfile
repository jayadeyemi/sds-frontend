FROM docker.io/library/php:8.2.33-apache-trixie@sha256:7e06895d44c29647db123c1b6410dbd7765ccbdd36054b941325ce59a486397b AS php-builder

ARG DEBIAN_SNAPSHOT=20260816T000000Z
ARG LIBXML_VERSION=2.15.3
ARG LIBXML_SHA256=78262a6e7ac170d6528ebfe2efccdf220191a5af6a6cd61ea4a9a9a5042c7a07
ARG SOURCE_DATE_EPOCH

ENV PKG_CONFIG_PATH=/usr/local/lib/pkgconfig \
    LD_LIBRARY_PATH=/usr/local/lib \
    SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH}

RUN sed -i \
      -e "s|http://deb.debian.org/debian-security|https://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}|" \
      -e "s|http://deb.debian.org/debian|https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}|" \
      -e 's| trixie-updates||' \
      /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
      apache2-dev=2.4.68-1~deb13u1 \
      libargon2-dev=0~20190702+dfsg-4+b2 \
      libcurl4-openssl-dev=8.14.1-2+deb13u4 \
      libfreetype-dev=2.13.3+dfsg-1+deb13u1 \
      libicu-dev=76.1-4 \
      libjpeg62-turbo-dev=1:2.1.5-4 \
      liblzma-dev=5.8.1-1+deb13u1 \
      libonig-dev=6.9.9-1+b1 \
      libpng-dev=1.6.48-1+deb13u5 \
      libreadline-dev=8.2-6 \
      libsodium-dev=1.0.18-1+deb13u1 \
      libsqlite3-dev=3.46.1-7+deb13u1 \
      libssl-dev=3.5.6-1~deb13u2 \
      libzip-dev=1.11.3-2 \
      zlib1g-dev=1:1.3.dfsg+really1.3.1-1+b1 \
    && rm -rf /var/lib/apt/lists/*

RUN curl --fail --location --proto '=https' --tlsv1.2 \
      "https://download.gnome.org/sources/libxml2/2.15/libxml2-${LIBXML_VERSION}.tar.xz" \
      --output /tmp/libxml2.tar.xz \
    && echo "${LIBXML_SHA256}  /tmp/libxml2.tar.xz" | sha256sum --check --strict \
    && mkdir /tmp/libxml2 \
    && tar --extract --xz --file /tmp/libxml2.tar.xz --directory /tmp/libxml2 --strip-components=1 \
    && cd /tmp/libxml2 \
    && ./configure \
      --prefix=/usr/local \
      --disable-static \
      --without-python \
    && make -j"$(nproc)" \
    && make check \
    && make install \
    && rm -rf /tmp/libxml2 /tmp/libxml2.tar.xz \
    && ldconfig

RUN docker-php-source extract \
    && test -n "${SOURCE_DATE_EPOCH}" \
    && cd /usr/src/php \
    && ./configure \
      --build="$(dpkg-architecture --query DEB_BUILD_GNU_TYPE)" \
      --sysconfdir=/usr/local/etc \
      --with-config-file-path=/usr/local/etc/php \
      --with-config-file-scan-dir=/usr/local/etc/php/conf.d \
      --enable-option-checking=fatal \
      --with-mhash \
      --with-pic \
      --enable-mbstring \
      --enable-mysqlnd \
      --with-password-argon2 \
      --with-sodium=shared \
      --with-pdo-sqlite=/usr \
      --with-sqlite3=/usr \
      --with-curl \
      --with-iconv \
      --with-openssl \
      --with-readline \
      --with-zlib \
      --disable-phpdbg \
      --with-pear \
      --with-libdir="lib/$(dpkg-architecture --query DEB_HOST_MULTIARCH)" \
      --disable-cgi \
      --with-apxs2 \
      --enable-gd \
      --with-freetype \
      --with-jpeg \
      --enable-intl \
      --with-pdo-mysql \
      --with-zip \
    && make -j"$(nproc)" \
    && make install \
    && docker-php-source delete \
    && ldconfig \
    && php -r 'exit(LIBXML_DOTTED_VERSION === "2.15.3" ? 0 : 1);' \
    && php -r 'foreach (["dom", "SimpleXML", "xml", "xmlreader", "xmlwriter", "curl", "gd", "intl", "mbstring", "pdo_mysql", "zip"] as $extension) { if (!extension_loaded($extension)) { fwrite(STDERR, "missing extension {$extension}\n"); exit(1); } }'

FROM docker.io/library/php:8.2.33-apache-trixie@sha256:7e06895d44c29647db123c1b6410dbd7765ccbdd36054b941325ce59a486397b AS runtime-base

ARG SOURCE_REVISION=cb924d5edd0867c8b3c3ad68d69870819a77d98b
ARG DEBIAN_SNAPSHOT=20260816T000000Z
LABEL org.opencontainers.image.source="https://github.com/indiana-university/sds-frontend" \
      org.opencontainers.image.revision="${SOURCE_REVISION}" \
      org.opencontainers.image.title="SDS frontend packaging candidate"

ENV APPLICATION_ENV=production \
    OMEKA_RUNTIME_CONFIG_DIR=/run/omeka

RUN sed -i \
      -e "s|http://deb.debian.org/debian-security|https://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}|" \
      -e "s|http://deb.debian.org/debian|https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}|" \
      -e 's| trixie-updates||' \
      /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
      ghostscript=10.05.1~dfsg-1+deb13u1 \
      imagemagick=8:7.1.1.43+dfsg1-1+deb13u11 \
      libaprutil1-dbd-sqlite3=1.6.3-3+deb13u1 \
      libaprutil1-ldap=1.6.3-3+deb13u1 \
      libaprutil1t64=1.6.3-3+deb13u1 \
      libfreetype6=2.13.3+dfsg-1+deb13u1 \
      libicu76=76.1-4 \
      libjpeg62-turbo=1:2.1.5-4 \
      libpng16-16t64=1.6.48-1+deb13u5 \
      libtiff6=4.7.0-3+deb13u3 \
      libzip5=1.11.3-2 \
      poppler-utils=25.03.0-5+deb13u4 \
    && apt-get purge -y --auto-remove \
      autoconf \
      dpkg-dev \
      file \
      g++ \
      gcc \
      libc6-dev \
      linux-libc-dev \
      make \
      pkg-config \
      re2c \
    && rm -rf /var/lib/apt/lists/* \
      /usr/local/include/php \
      /usr/local/lib/php/build \
      /usr/src/php* \
    && rm -f /usr/local/bin/php-config /usr/local/bin/phpize \
      /usr/local/php/man/man1/php-config.1 /usr/local/php/man/man1/phpize.1 \
    && rm -f /var/cache/ldconfig/aux-cache /var/log/alternatives.log \
      /var/log/apt/history.log /var/log/apt/term.log /var/log/dpkg.log

COPY --from=php-builder /usr/local/bin/php /usr/local/bin/php
COPY --from=php-builder /usr/local/lib/libxml2.so* /usr/local/lib/
COPY --from=php-builder /usr/local/lib/php/extensions/ /usr/local/lib/php/extensions/
COPY --from=php-builder /usr/lib/apache2/modules/libphp.so /usr/lib/apache2/modules/libphp.so

RUN ldconfig \
    && php -r 'exit(LIBXML_DOTTED_VERSION === "2.15.3" ? 0 : 1);' \
    && php -r 'foreach (["dom", "SimpleXML", "xml", "xmlreader", "xmlwriter", "curl", "gd", "intl", "mbstring", "pdo_mysql", "zip"] as $extension) { if (!extension_loaded($extension)) { fwrite(STDERR, "missing extension {$extension}\n"); exit(1); } }' \
    && rm -f /var/cache/ldconfig/aux-cache

RUN mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini" \
    && a2enmod rewrite headers \
    && sed -ri 's!Listen 80!Listen 8080!' /etc/apache2/ports.conf \
    && sed -ri 's!<VirtualHost \*:80>!<VirtualHost *:8080>!' /etc/apache2/sites-available/000-default.conf \
    && printf '%s\n' \
      'APACHE_RUN_USER=#10001' \
      'APACHE_RUN_GROUP=#10001' \
      'APACHE_RUN_DIR=/tmp/apache2' \
      'APACHE_LOCK_DIR=/tmp/apache2' \
      'APACHE_PID_FILE=/tmp/apache2/apache2.pid' \
      'APACHE_LOG_DIR=/tmp/apache2' \
      'export APACHE_RUN_USER APACHE_RUN_GROUP APACHE_RUN_DIR APACHE_LOCK_DIR APACHE_PID_FILE APACHE_LOG_DIR' \
      >> /etc/apache2/envvars \
    && printf '%s\n' 'ServerName localhost' >> /etc/apache2/apache2.conf \
    && printf '%s\n' 'session.save_path=/tmp/php-sessions' 'upload_tmp_dir=/tmp' > "$PHP_INI_DIR/conf.d/sds-runtime.ini"

COPY omeka/SDS_2_0/omekaS_v_4_1_1/ /var/www/html/
COPY packaging/ /opt/sds-packaging/
COPY packaging/imagemagick-policy.xml /etc/ImageMagick-7/policy.xml
COPY ["omeka/SDS Core Code Files to Replace/", "/tmp/sds-core/"]
COPY ["omeka/SDS Theme for Omeka S/SDS_theme/", "/tmp/sds-theme/"]

RUN /opt/sds-packaging/apply-substitutions.sh /tmp/sds-core /tmp/sds-theme /var/www/html \
    && rm -rf /tmp/sds-core /tmp/sds-theme \
    && rm -f /var/www/html/config/local.config.php /var/www/html/config/database.ini \
    && ln -s /run/omeka/local.config.php /var/www/html/config/local.config.php \
    && ln -s /run/omeka/database.ini /var/www/html/config/database.ini \
    && rm -rf /var/www/html/files \
    && ln -s /var/lib/omeka/files /var/www/html/files \
    && install -d -o 10001 -g 10001 -m 0750 /run/omeka /var/lib/omeka/files /var/lib/omeka/logs \
    && chown -R 10001:10001 /var/www/html /opt/sds-packaging \
    && find /var/www/html -type d -exec chmod 0755 {} + \
    && find /var/www/html -type f -exec chmod 0644 {} + \
    && chmod 0755 /opt/sds-packaging/entrypoint.sh /opt/sds-packaging/apply-substitutions.sh \
    && chmod 0644 /etc/ImageMagick-7/policy.xml \
    && php -l /opt/sds-packaging/render-config.php \
    && php -l /var/www/html/index.php \
    && php -l /var/www/html/application/Module.php

WORKDIR /var/www/html
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["/opt/sds-packaging/entrypoint.sh"]

FROM runtime-base AS debug

USER root
LABEL io.openstack-hub.sds.deployable="false" \
      io.openstack-hub.sds.purpose="local diagnostics only"
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      autoconf=2.72-3.1 \
      dpkg-dev=1.22.22 \
      file=1:5.46-5 \
      g++=4:14.2.0-1 \
      gcc=4:14.2.0-1 \
      libc6-dev=2.41-12+deb13u3 \
      linux-libc-dev=6.12.100-1 \
      make=4.4.1-2 \
      pkg-config=1.8.1-4 \
      re2c=4.1-1 \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /var/cache/ldconfig/aux-cache /var/log/alternatives.log \
      /var/log/apt/history.log /var/log/apt/term.log /var/log/dpkg.log
USER 10001:10001

FROM runtime-base AS runtime
