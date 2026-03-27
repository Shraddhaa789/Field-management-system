document.querySelector("input[name='email']").addEventListener("input", function () {
    const email = this.value;

    const roleText = document.getElementById("role-info");

    if (email.includes("admin")) {
        roleText.innerText = "Logging in as Admin";
    } else if (email.includes("emp")) {
        roleText.innerText = "Logging in as Employee";
    } else {
        roleText.innerText = "";
    }
});
