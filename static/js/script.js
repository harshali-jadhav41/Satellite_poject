// ================= IMAGE PREVIEW =================
function previewImage(input) {
    const preview = document.getElementById("preview");

    if (input.files && input.files[0] && preview) {
        const reader = new FileReader();

        reader.onload = function(e) {
            preview.src = e.target.result;
            preview.style.display = "block";
        };

        reader.readAsDataURL(input.files[0]);
    }
}


// ================= CONFIRM LOGOUT =================
function confirmLogout(){
    return confirm("Are you sure you want to logout?");
}


// ================= LOADING FOR PREDICT =================
function showPredictLoading(){
    let btn = document.getElementById("predictBtn");

    if(btn){
        btn.innerHTML = "Processing Image...";
        btn.disabled = true;
    }
}


// ================= REGISTER VALIDATION =================
function validateRegisterForm() {

    let username = document.getElementById("username").value.trim();
    let email = document.getElementById("email").value.trim();
    let password = document.getElementById("password").value.trim();
    let confirmPassword = document.getElementById("confirm_password").value.trim();

    // EMPTY CHECK
    if (username === "" || email === "" || password === "" || confirmPassword === "") {
        showPopup("⚠ Please fill all fields", "error");
        return false;
    }

    // EMAIL CHECK
    let emailPattern = /^[^ ]+@[^ ]+\.[a-z]{2,3}$/;
    if (!email.match(emailPattern)) {
        showPopup("⚠ Enter valid email", "error");
        return false;
    }

    // PASSWORD LENGTH
    if (password.length < 6) {
        showPopup("⚠ Password must be at least 6 characters", "error");
        return false;
    }

    // PASSWORD MATCH
    if (password !== confirmPassword) {
        showPopup("⚠ Passwords do not match", "error");
        return false;
    }

    // ✅ ONLY AFTER VALIDATION → SHOW LOADING
    showRegisterLoading();

    return true;
}


// ================= REGISTER LOADING =================
function showRegisterLoading() {
    let btn = document.getElementById("registerBtn");

    if(btn){
        btn.innerHTML = "Creating Account...";
        btn.disabled = true;
    }
}


// ================= POPUP =================
function showPopup(message, type) {
    let popup = document.getElementById("popup");

    if(!popup) return;

    popup.innerHTML = message;
    popup.style.display = "block";

    popup.style.background = (type === "error") ? "#ff4d4d" : "#28a745";

    setTimeout(() => {
        popup.style.display = "none";
    }, 3000);
}


// ================= TOGGLE PASSWORD =================
function togglePassword() {
    let password = document.getElementById("password");
    if(password){
        password.type = password.type === "password" ? "text" : "password";
    }
}

function toggleConfirmPassword() {
    let confirmPassword = document.getElementById("confirm_password");
    if(confirmPassword){
        confirmPassword.type = confirmPassword.type === "password" ? "text" : "password";
    }
}