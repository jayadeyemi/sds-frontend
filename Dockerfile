FROM docker.io/library/php:8.2.33-apache-bookworm@sha256:6881882e17f94400246345313750a8e417525ca71d659546b8baf3a2a1ed245b

ARG SOURCE_REVISION=cb924d5edd0867c8b3c3ad68d69870819a77d98b
LABEL org.opencontainers.image.source="https://github.com/indiana-university/sds-frontend" \
      org.opencontainers.image.revision="${SOURCE_REVISION}" \
      org.opencontainers.image.title="SDS frontend packaging candidate"

ENV APPLICATION_ENV=production \
    OMEKA_RUNTIME_CONFIG_DIR=/run/omeka

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      ghostscript=10.0.0~dfsg-11+deb12u8 \
      imagemagick=8:6.9.11.60+dfsg-1.6+deb12u13 \
      libcurl4-openssl-dev=7.88.1-10+deb12u15 \
      libfreetype6-dev=2.12.1+dfsg-5+deb12u4 \
      libicu-dev=72.1-3+deb12u1 \
      libjpeg62-turbo-dev=1:2.1.5-2 \
      libonig-dev=6.9.8-1 \
      libpng-dev=1.6.39-2+deb12u5 \
      libzip-dev=1.7.3-1+b1 \
      poppler-utils=22.12.0-2+deb12u3 \
    && docker-php-ext-configure gd --with-freetype --with-jpeg \
    && docker-php-ext-install -j"$(nproc)" curl gd intl mbstring pdo_mysql zip \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /var/cache/ldconfig/aux-cache /var/log/alternatives.log \
      /var/log/apt/history.log /var/log/apt/term.log /var/log/dpkg.log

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
    && php -l /opt/sds-packaging/render-config.php \
    && php -l /var/www/html/index.php \
    && php -l /var/www/html/application/Module.php

WORKDIR /var/www/html
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["/opt/sds-packaging/entrypoint.sh"]
