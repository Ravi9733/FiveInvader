package io.github.ravi9733.fiveinvader;

import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;

import org.libsdl.app.SDLActivity;

/**
 * SDL2 host activity. The current native installer accepts filesystem paths,
 * so request Android's user-controlled all-files access setting before setup.
 */
public final class FiveInvaderActivity extends SDLActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R
                && !Environment.isExternalStorageManager()) {
            Intent intent = new Intent(
                    Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                    Uri.parse("package:" + getPackageName()));
            try {
                startActivity(intent);
            } catch (Exception ignored) {
                // Some Android builds do not expose the app-specific settings
                // screen. Keep the launcher usable if the general settings
                // fallback is also unavailable; installation can report the
                // missing storage permission when the user selects a game.
                try {
                    startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
                } catch (Exception ignoredFallback) {
                    // Do not crash the SDL activity during startup.
                }
            }
        }
    }
}
