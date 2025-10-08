<?php
// to run this download xampp and then paste
// the folder of the server in xampp/htdocs for windows
// or opt/lampp/htdocs for linux
// then run the server in xampp

$servername = "localhost";
$username = "root";
$password = ""; // Set your MySQL root password here
$dbname = "test_db";

// Create connection
$conn = new mysqli($servername, $username, $password, $dbname);

// Check connection
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}
?>