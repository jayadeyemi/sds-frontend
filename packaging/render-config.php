<?php
declare(strict_types=1);

function fail(string $message): never
{
    fwrite(STDERR, "configuration error: {$message}\n");
    exit(2);
}

function input(string $name): string
{
    $direct = getenv($name);
    $file = getenv("{$name}_FILE");
    if ($direct !== false && $file !== false) {
        fail("{$name} and {$name}_FILE are mutually exclusive");
    }
    if ($direct === false && $file === false) {
        fail("missing required input {$name} or {$name}_FILE");
    }
    if ($file !== false) {
        $value = @file_get_contents($file);
        if ($value === false) {
            fail("unable to read {$name}_FILE");
        }
        $value = rtrim($value, "\r\n");
    } else {
        $value = $direct;
    }
    if (str_contains($value, "\n") || str_contains($value, "\r")) {
        fail("{$name} must be a single-line value");
    }
    return $value;
}

function php_string(string $value): string
{
    return "'" . str_replace(["\\", "'"], ["\\\\", "\\'"], $value) . "'";
}

function write_atomic(string $path, string $content): void
{
    $directory = dirname($path);
    if (!is_dir($directory) && !mkdir($directory, 0700, true)) {
        fail("unable to create runtime configuration directory");
    }
    $temporary = tempnam($directory, ".config.");
    if ($temporary === false) {
        fail("unable to create temporary configuration");
    }
    if (file_put_contents($temporary, $content, LOCK_EX) === false) {
        @unlink($temporary);
        fail("unable to write temporary configuration");
    }
    chmod($temporary, 0600);
    if (!rename($temporary, $path)) {
        @unlink($temporary);
        fail("unable to install runtime configuration");
    }
}

if ($argc !== 2) {
    fail("usage: render-config.php OUTPUT_DIRECTORY");
}

$database = sprintf(
    "user = %s\npassword = %s\ndbname = %s\nhost = %s\nport = %s\n",
    json_encode(input('OMEKA_DB_USER'), JSON_THROW_ON_ERROR),
    json_encode(input('OMEKA_DB_PASSWORD'), JSON_THROW_ON_ERROR),
    json_encode(input('OMEKA_DB_NAME'), JSON_THROW_ON_ERROR),
    json_encode(input('OMEKA_DB_HOST'), JSON_THROW_ON_ERROR),
    json_encode(input('OMEKA_DB_PORT'), JSON_THROW_ON_ERROR),
);

$local = <<<'PHP'
<?php
return [
    'logger' => [
        'log' => false,
        'priority' => \Laminas\Log\Logger::NOTICE,
    ],
    'http_client' => [
        'sslcapath' => null,
        'sslcafile' => null,
    ],
    'cli' => [
        'phpcli_path' => null,
    ],
    'thumbnails' => [
        'types' => [
            'large' => ['constraint' => 800],
            'medium' => ['constraint' => 200],
            'square' => ['constraint' => 200],
        ],
        'thumbnailer_options' => [
            'imagemagick_dir' => null,
        ],
    ],
    'translator' => [
        'locale' => 'en_US',
    ],
    'service_manager' => [
        'aliases' => [
            'Omeka\File\Store' => 'Omeka\File\Store\Local',
            'Omeka\File\Thumbnailer' => 'Omeka\File\Thumbnailer\ImageMagick',
        ],
    ],
    'oidc' => [
        'client_id' => __OIDC_CLIENT_ID__,
        'client_secret' => __OIDC_CLIENT_SECRET__,
    ],
];
PHP;

$local = str_replace(
    ['__OIDC_CLIENT_ID__', '__OIDC_CLIENT_SECRET__'],
    [php_string(input('OMEKA_OIDC_CLIENT_ID')), php_string(input('OMEKA_OIDC_CLIENT_SECRET'))],
    $local,
);

$output = rtrim($argv[1], '/');
write_atomic("{$output}/database.ini", $database);
write_atomic("{$output}/local.config.php", $local);
fwrite(STDOUT, "rendered database.ini and local.config.php\n");

