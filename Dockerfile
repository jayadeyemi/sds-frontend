FROM docker.io/library/php:8.2.29-apache-bookworm@sha256:c2408ddfc8988020e521f5a666cf23e11cba795f03fc1dbc4b1c233337ca7d5f

ARG SOURCE_REVISION=cb924d5edd0867c8b3c3ad68d69870819a77d98b
LABEL org.opencontainers.image.source="https://github.com/indiana-university/sds-frontend" \
      org.opencontainers.image.revision="${SOURCE_REVISION}" \
      org.opencontainers.image.title="SDS frontend packaging candidate"

ENV APPLICATION_ENV=production \
    OMEKA_RUNTIME_CONFIG_DIR=/run/omeka

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      ghostscript \
      imagemagick \
      libcurl4-openssl-dev \
      libfreetype6-dev \
      libicu-dev \
      libjpeg62-turbo-dev \
      libonig-dev \
      libpng-dev \
      libzip-dev \
      poppler-utils \
    && docker-php-ext-configure gd --with-freetype --with-jpeg \
    && docker-php-ext-install -j"$(nproc)" curl gd intl mbstring pdo_mysql zip \
    && rm -rf /var/lib/apt/lists/*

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
