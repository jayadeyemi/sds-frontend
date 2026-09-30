<?php

declare(strict_types=1);

use Facile\JoseVerifier\JWK\JwksProviderBuilder;
use Facile\OpenIDClient\Client\ClientBuilder;
use Facile\OpenIDClient\Client\Metadata\ClientMetadata;
use Facile\OpenIDClient\Issuer\IssuerBuilder;
use Facile\OpenIDClient\Issuer\Metadata\Provider\MetadataProviderBuilder;
use Facile\OpenIDClient\Service\Builder\AuthorizationServiceBuilder;
use Facile\OpenIDClient\Service\Builder\UserInfoServiceBuilder;
use GuzzleHttp\Client;
use GuzzleHttp\Exception\RequestException;
use GuzzleHttp\Psr7\HttpFactory;

require '/var/www/html/modules/OIDC/vendor/autoload.php';

function require_true(bool $condition, string $message): void
{
    if (!$condition) {
        fwrite(STDERR, $message . PHP_EOL);
        exit(1);
    }
}

$discoveryUrl = getenv('OIDC_DISCOVERY_URL');
$expectedIssuer = getenv('OIDC_EXPECTED_ISSUER');
$redirectUrl = getenv('OIDC_REDIRECT_URL');
$digestUrl = getenv('OIDC_DIGEST_URL');
$caFile = '/opt/oidc-test-ca.pem';
require_true(
    is_string($discoveryUrl) && is_string($expectedIssuer) && is_string($redirectUrl),
    'OIDC fixture environment is incomplete'
);

$untrusted = new Client(['timeout' => 5]);
$tlsRejected = false;
try {
    $untrusted->request('GET', $discoveryUrl);
} catch (RequestException $exception) {
    $tlsRejected = true;
}
require_true($tlsRejected, 'untrusted fixture certificate was accepted');

$http = new Client([
    'verify' => $caFile,
    'timeout' => 5,
    'allow_redirects' => ['max' => 3, 'protocols' => ['https']],
]);
$factory = new HttpFactory();
$metadataBuilder = (new MetadataProviderBuilder())
    ->setHttpClient($http)
    ->setRequestFactory($factory)
    ->setUriFactory($factory);
$jwksBuilder = new JwksProviderBuilder();
if (method_exists($jwksBuilder, 'withHttpClient')) {
    $jwksBuilder = $jwksBuilder
        ->withHttpClient($http)
        ->withRequestFactory($factory);
} else {
    $jwksBuilder
        ->setHttpClient($http)
        ->setRequestFactory($factory);
}
$issuer = (new IssuerBuilder())
    ->setMetadataProviderBuilder($metadataBuilder)
    ->setJwksProviderBuilder($jwksBuilder)
    ->build($discoveryUrl);
$metadata = $issuer->getMetadata();
require_true($metadata->getIssuer() === $expectedIssuer, 'discovered issuer does not match configured issuer');
foreach ([$metadata->getAuthorizationEndpoint(), $metadata->getTokenEndpoint(), $metadata->getJwksUri(), $metadata->getUserinfoEndpoint()] as $endpoint) {
    require_true(is_string($endpoint) && str_starts_with($endpoint, 'https://'), 'OIDC endpoint is not HTTPS');
}

$clientMetadata = ClientMetadata::fromArray([
    'client_id' => 'synthetic-client',
    'client_secret' => 'synthetic-secret',
    'token_endpoint_auth_method' => 'client_secret_basic',
    'redirect_uris' => ['https://sds.example.invalid/oidc/redirect'],
]);
$client = (new ClientBuilder())
    ->setIssuer($issuer)
    ->setClientMetadata($clientMetadata)
    ->setHttpClient($http)
    ->build();
$authorization = (new AuthorizationServiceBuilder())
    ->setHttpClient($http)
    ->setRequestFactory($factory)
    ->build();
$authorizationUri = $authorization->getAuthorizationUri($client, [
    'scope' => 'openid email',
    'state' => 'synthetic-state',
    'nonce' => 'synthetic-nonce',
]);
$authorizationQuery = [];
parse_str((string) parse_url($authorizationUri, PHP_URL_QUERY), $authorizationQuery);
require_true(str_starts_with($authorizationUri, $metadata->getAuthorizationEndpoint()), 'authorization redirect endpoint changed');
require_true(($authorizationQuery['state'] ?? null) === 'synthetic-state', 'authorization state was lost');
require_true(($authorizationQuery['nonce'] ?? null) === 'synthetic-nonce', 'authorization nonce was lost');

$tokenSet = $authorization->callback($client, ['code' => 'synthetic-code', 'state' => 'synthetic-state']);
require_true($tokenSet->getAccessToken() === 'synthetic-access-token', 'token exchange failed');
require_true($tokenSet->getTokenType() === 'Bearer', 'token type changed');
require_true($issuer->getJwksProvider()->getJwks() === ['keys' => []], 'JWKS retrieval failed');
$userInfo = (new UserInfoServiceBuilder())
    ->setHttpClient($http)
    ->setRequestFactory($factory)
    ->build()
    ->getUserInfo($client, $tokenSet);
require_true(($userInfo['email'] ?? null) === 'synthetic-user@example.invalid', 'user-info retrieval failed');

$redirectResponse = $http->request('GET', $redirectUrl, [
    'headers' => [
        'Authorization' => 'Basic must-not-cross-origin',
        'Cookie' => 'synthetic-session=must-not-cross-origin',
    ],
]);
$redirectObservation = json_decode((string) $redirectResponse->getBody(), true, 512, JSON_THROW_ON_ERROR);
require_true(($redirectObservation['authorization'] ?? '') === '', 'Authorization crossed an origin boundary');
require_true(($redirectObservation['cookie'] ?? '') === '', 'Cookie crossed an origin boundary');

$digestResponse = $http->request('GET', $digestUrl, ['http_errors' => false, 'allow_redirects' => false]);
require_true($digestResponse->getStatusCode() === 401, 'Digest challenge fixture changed');
require_true(!str_starts_with($digestResponse->getHeaderLine('X-Observed-Authorization'), 'Digest '), 'Digest authentication was used');

echo "OIDC discovery, authorization, token, JWKS, user-info, TLS, and redirect checks passed\n";
