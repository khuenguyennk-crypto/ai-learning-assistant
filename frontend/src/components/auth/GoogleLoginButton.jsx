import { GoogleLogin } from "@react-oauth/google";

// Google trả về "credential" (id_token) -> chuyển cho onCredential để gửi lên Auth Service
function GoogleLoginButton({ onCredential, onError }) {
    return (
        <GoogleLogin
            onSuccess={(response) => onCredential(response.credential)}
            onError={() => onError?.("Không thể đăng nhập bằng Google")}
            text="signin_with"
            shape="pill"
            size="large"
        />
    );
}

export default GoogleLoginButton;
