<?php
/**
 * SSRF DEMO (Button-based):
 * --------------------------------
 * This script has multiple buttons, each supposed to fetch a different resource.
 * However, it is trivial to intercept the request and alter the resource URL.
 * Place this file in your XAMPP htdocs folder (e.g., C:\xampp\htdocs\ssrf_buttons.php).
 * Access it at: http://localhost/ssrf_demo.php
 */

// Simple function to fetch and display the contents
function fetchUrl($url) {
    // Intentionally vulnerable: no real validation of $url
    $content = @file_get_contents($url);

    if ($content === false) {
        echo "<p style='color:red;'>Failed to fetch contents from: " . htmlspecialchars($url) . "</p>";
    } else {
        echo "<h3>Fetched response from: " . htmlspecialchars($url) . "</h3>";
        echo "<pre>" . htmlspecialchars($content) . "</pre>";
    }
}

// Check for form submission
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    // The hidden input 'target_url' is meant to be "fixed"—but an attacker can alter it
    $chosenUrl = $_POST['target_url'] ?? '';

    // Demonstrate an SSRF by fetching user-supplied (or “button-supplied”) URL
    fetchUrl($chosenUrl);
} else {
    // Display the page with buttons
    ?>
    <!DOCTYPE html>
    <html>
    <head>
        <title>SSRF Buttons Demo</title>
    </head>
    <body>
        <h1>SSRF Demonstration (No Text Box)</h1>
        <p>
            These buttons appear to fetch specific, fixed URLs. However, attackers can intercept
            or modify the request to supply any URL, including internal or private addresses,
            leading to a Server-Side Request Forgery vulnerability.
        </p>

        <!-- Button 1: Supposed to fetch google.com -->
        <form method="POST" style="display:inline-block;">
            <input type="hidden" name="target_url" value="http://www.google.com">
            <button type="submit">Fetch Google</button>
        </form>

        <!-- Button 2: Supposed to fetch example.com -->
        <form method="POST" style="display:inline-block;">
            <input type="hidden" name="target_url" value="http://www.example.com">
            <button type="submit">Fetch Example.com</button>
        </form>

        <!-- Button 3: Supposed to fetch placeholder.com -->
        <form method="POST" style="display:inline-block;">
            <input type="hidden" name="target_url" value="https://via.placeholder.com/150">
            <button type="submit">Fetch Placeholder Image</button>
        </form>
    </body>
    </html>
    <?php
}
