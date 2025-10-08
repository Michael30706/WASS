<?php
// 1. Check if a 'url' parameter is passed via GET
if (isset($_GET['url']) && isset($_GET['vul'])) {
    // Grab the 'url' query parameter
    $url = $_GET['url'];
    $vul = $_GET['vul'];

    $data = $vul . ' ---> ' . $url;
    // 2. Append the user input to the text file
    // 'data.txt' will be created if it doesn't exist
    file_put_contents('data.txt', $data . PHP_EOL, FILE_APPEND);
}

// 3. Read the file content and display it
if (file_exists('data.txt')) {
    $fileContent = file_get_contents('data.txt');
    // Convert new lines to <br> and apply htmlspecialchars for basic HTML safety
    echo '<h1>' . nl2br(htmlspecialchars($fileContent)) . '</h1>';
} else {
    echo "No data has been written yet.";
}
?>
