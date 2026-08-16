<?php

declare(strict_types=1);

function require_true(bool $condition, string $message): void
{
    if (!$condition) {
        fwrite(STDERR, $message . PHP_EOL);
        exit(1);
    }
}

require_true(LIBXML_DOTTED_VERSION === '2.15.3', 'unexpected libxml runtime');

$xml = <<<'XML'
<?xml version="1.0"?>
<catalog xmlns:sds="urn:openstack-hub:sds">
  <sds:item id="one"><sds:title>Verified XML</sds:title></sds:item>
</catalog>
XML;

$document = new DOMDocument();
require_true($document->loadXML($xml, LIBXML_NONET), 'DOM failed to parse normal XML');
$xpath = new DOMXPath($document);
$xpath->registerNamespace('sds', 'urn:openstack-hub:sds');
require_true(
    $xpath->evaluate('string(/catalog/sds:item/sds:title)') === 'Verified XML',
    'DOM namespace query changed'
);

$simple = simplexml_load_string($xml, SimpleXMLElement::class, LIBXML_NONET);
require_true($simple !== false, 'SimpleXML failed to parse normal XML');
$simple->registerXPathNamespace('sds', 'urn:openstack-hub:sds');
$titles = $simple->xpath('/catalog/sds:item/sds:title');
require_true((string) $titles[0] === 'Verified XML', 'SimpleXML namespace query changed');

$reader = new XMLReader();
require_true($reader->XML($xml, null, LIBXML_NONET), 'XMLReader initialization failed');
$seenTitle = false;
while ($reader->read()) {
    if ($reader->nodeType === XMLReader::ELEMENT && $reader->localName === 'title') {
        $seenTitle = $reader->readString() === 'Verified XML';
    }
}
$reader->close();
require_true($seenTitle, 'XMLReader content changed');

$writer = new XMLWriter();
$writer->openMemory();
$writer->startDocument('1.0', 'UTF-8');
$writer->writeElement('status', 'ready');
$writer->endDocument();
require_true(str_contains($writer->outputMemory(), '<status>ready</status>'), 'XMLWriter output changed');

libxml_use_internal_errors(true);
$malformed = new DOMDocument();
require_true(!$malformed->loadXML('<root><unclosed></root>', LIBXML_NONET), 'malformed XML was accepted');
require_true(count(libxml_get_errors()) > 0, 'malformed XML produced no controlled error');
libxml_clear_errors();

file_put_contents('/tmp/xml-secret', 'synthetic-secret-must-not-expand');
$externalLoads = 0;
libxml_set_external_entity_loader(
    static function () use (&$externalLoads) {
        ++$externalLoads;
        return null;
    }
);
$xxe = <<<'XML'
<?xml version="1.0"?>
<!DOCTYPE root [<!ENTITY local SYSTEM "file:///tmp/xml-secret"><!ENTITY remote SYSTEM "https://127.0.0.1:9/secret">]>
<root>&local;&remote;</root>
XML;
$xxeDocument = new DOMDocument();
require_true($xxeDocument->loadXML($xxe, LIBXML_NONET), 'safe XXE document parse failed');
require_true(!str_contains($xxeDocument->textContent, 'synthetic-secret'), 'external entity disclosed a secret');
require_true($externalLoads === 0, 'external entity retrieval was attempted');
libxml_set_external_entity_loader(null);

require '/var/www/html/modules/Statistics/vendor/autoload.php';
$spreadsheet = '/tmp/xml-compatibility.xlsx';
$spreadsheetWriter = OpenSpout\Writer\Common\Creator\WriterFactory::createFromFile($spreadsheet);
$spreadsheetWriter->openToFile($spreadsheet);
$spreadsheetWriter->addRow(
    OpenSpout\Writer\Common\Creator\WriterEntityFactory::createRowFromArray(['SDS', 'verified'])
);
$spreadsheetWriter->close();
$spreadsheetReader = OpenSpout\Reader\Common\Creator\ReaderFactory::createFromFile($spreadsheet);
$spreadsheetReader->open($spreadsheet);
$spreadsheetValues = [];
foreach ($spreadsheetReader->getSheetIterator() as $sheet) {
    foreach ($sheet->getRowIterator() as $row) {
        foreach ($row->getCells() as $cell) {
            $spreadsheetValues[] = $cell->getValue();
        }
    }
}
$spreadsheetReader->close();
require_true($spreadsheetValues === ['SDS', 'verified'], 'spreadsheet XML round trip changed');

echo "DOM, SimpleXML, XMLReader, XMLWriter, malformed XML, XXE, and spreadsheet checks passed\n";
