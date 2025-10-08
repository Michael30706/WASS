<?php
include 'db.php';

if ($_SERVER["REQUEST_METHOD"] == "POST") {
    $username = $_POST['username'];

    // Vulnerable SQL query
    $sql = "SELECT * FROM users WHERE username = '$username'";

    $result = $conn->query($sql);

    if ($result->num_rows > 0) {
        // Output data of each row
        while($row = $result->fetch_assoc()) {
            echo "ID: " . $row["id"]. " - Name: " . $row["username"]. "<br>";
        }
    } else {
        echo "0 results";
    }
}
?>

<!DOCTYPE html>
<html>
<head>
    <title>Vulnerable Site</title>
</head>
<body>
    <h1>Search User</h1>
    <form method="POST" action="">
        Username: <input type="text" name="username">
        <input type="submit" value="Search">
    </form>
</body>
</html>
