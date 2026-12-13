package io.github.ravi9733.fiveinvader;

import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.ParcelFileDescriptor;
import android.provider.DocumentsContract;
import android.provider.OpenableColumns;
import android.provider.Settings;
import android.system.Os;
import android.system.OsConstants;

import org.libsdl.app.SDLActivity;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

/**
 * SDL2 host activity and Android Storage Access Framework bridge.
 * Picked files stay open and are exposed through /proc/self/fd symlinks, so
 * multi-gigabyte game images are streamed rather than copied into app storage.
 */
public final class FiveInvaderActivity extends SDLActivity {
    private static final int REQUEST_SAF_SOURCE = 7102;
    private static final List<ParcelFileDescriptor> openSafFiles = new ArrayList<>();
    private boolean pendingFolderMode;
    private boolean awaitingStorageSettings;

    private static native void nativeOnSafResult(String path, boolean folderMode, String error);

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
    }

    /** Invoked by the native installer using SDL_AndroidGetActivity(). */
    public void openSafPicker(boolean folderMode) {
        runOnUiThread(() -> {
            pendingFolderMode = folderMode;
            if (folderMode && Build.VERSION.SDK_INT >= Build.VERSION_CODES.R
                    && !Environment.isExternalStorageManager()) {
                awaitingStorageSettings = true;
                Intent settingsIntent = new Intent(
                        Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                        Uri.parse("package:" + getPackageName()));
                try {
                    startActivity(settingsIntent);
                } catch (Exception error) {
                    try {
                        startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
                    } catch (Exception fallbackError) {
                        awaitingStorageSettings = false;
                        nativeOnSafResult("", true,
                                "Could not open Android All files access settings.");
                    }
                }
                return;
            }
            launchSafPicker(folderMode);
        });
    }

    private void launchSafPicker(boolean folderMode) {
        Intent intent;
        if (folderMode) {
            intent = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        } else {
            intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("*/*");
        }
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION
                | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        try {
            startActivityForResult(intent, REQUEST_SAF_SOURCE);
        } catch (Exception error) {
            nativeOnSafResult("", folderMode,
                    "Android file picker could not be opened: " + error.getMessage());
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQUEST_SAF_SOURCE) {
            return;
        }

        boolean folderMode = pendingFolderMode;
        pendingFolderMode = false;
        if (resultCode != RESULT_OK || data == null || data.getData() == null) {
            nativeOnSafResult("", folderMode, "");
            return;
        }

        Uri uri = data.getData();
        ParcelFileDescriptor pendingDescriptor = null;
        try {
            getContentResolver().takePersistableUriPermission(
                    uri, Intent.FLAG_GRANT_READ_URI_PERMISSION);
            if (folderMode) {
                String path = resolvePrimaryStorageTree(uri);
                if (path == null) {
                    nativeOnSafResult("", true,
                            "This folder provider is not a local primary-storage folder. "
                                    + "Use the path field or choose internal shared storage.");
                    return;
                }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R
                        && !Environment.isExternalStorageManager()) {
                    nativeOnSafResult("", true,
                            "Folder paths need All files access for this native build. "
                                    + "Enable it in app settings, then select the folder again.");
                    return;
                }
                nativeOnSafResult(path, true, "");
                return;
            }

            pendingDescriptor = getContentResolver().openFileDescriptor(uri, "r");
            if (pendingDescriptor == null) {
                throw new IllegalStateException("The selected document could not be opened.");
            }
            // ISO and XContent readers need random access; reject provider pipes.
            Os.lseek(pendingDescriptor.getFileDescriptor(), 0, OsConstants.SEEK_CUR);
            String displayName = queryDisplayName(uri);
            String safeName = displayName.replaceAll("[^A-Za-z0-9._-]", "_");
            if (safeName.isEmpty() || safeName.equals(".") || safeName.equals("..")) {
                safeName = "selected_game_source.bin";
            }
            File link = new File(getCacheDir(),
                    "saf_" + System.nanoTime() + "_" + safeName);
            Os.symlink("/proc/self/fd/" + pendingDescriptor.getFd(), link.getAbsolutePath());
            openSafFiles.add(pendingDescriptor); // Keep the descriptor valid during native parsing.
            pendingDescriptor = null;
            nativeOnSafResult(link.getAbsolutePath(), false, "");
        } catch (Exception error) {
            if (pendingDescriptor != null) {
                try {
                    pendingDescriptor.close();
                } catch (Exception ignored) {
                    // Preserve the original picker error.
                }
            }
            nativeOnSafResult("", folderMode,
                    "Could not access the selected item: " + error.getMessage());
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (awaitingStorageSettings) {
            awaitingStorageSettings = false;
            if (Environment.isExternalStorageManager()) {
                launchSafPicker(true);
            } else {
                nativeOnSafResult("", true,
                        "All files access was not enabled. Grant it to select an extracted game folder.");
            }
        }
    }

    private String queryDisplayName(Uri uri) {
        try (Cursor cursor = getContentResolver().query(
                uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int column = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (column >= 0) {
                    String name = cursor.getString(column);
                    if (name != null && !name.isEmpty()) {
                        return name;
                    }
                }
            }
        }
        return "selected_game_source.bin";
    }

    private String resolvePrimaryStorageTree(Uri treeUri) throws Exception {
        String documentId = DocumentsContract.getTreeDocumentId(treeUri);
        int separator = documentId.indexOf(':');
        if (separator < 0 || !"primary".equalsIgnoreCase(documentId.substring(0, separator))) {
            return null;
        }
        String relative = documentId.substring(separator + 1);
        File root = Environment.getExternalStorageDirectory().getCanonicalFile();
        File selected = new File(root, relative).getCanonicalFile();
        String rootPath = root.getPath();
        if (!selected.getPath().equals(rootPath)
                && !selected.getPath().startsWith(rootPath + File.separator)) {
            return null;
        }
        return selected.getPath();
    }
}
