/*
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 */

package com.mrx7014.oplus15spoofer;

import android.os.Build;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

public class OPlus15Spoofer implements IXposedHookLoadPackage {

    private static final String MANUFACTURER = "OnePlus";
    private static final String BRAND = "OnePlus";
    private static final String MODEL = "OP611FL1";
    private static final String DEVICE = "OP611FL1";
    private static final String PRODUCT = "OP611FL1";
    private static final String NAME = "OnePlus 15";
    private static final String HARDWARE = "qcom";
    private static final String BOARD = "OP611FL1";

    @Override
    public void handleLoadPackage(XC_LoadPackage.LoadPackageParam lpparam) throws Throwable {
        XposedBridge.log("oplus15spoofer: Hooking into: " + lpparam.packageName);

        // Real Build fields
        XposedHelpers.setStaticObjectField(Build.class, "MANUFACTURER", MANUFACTURER);
        XposedHelpers.setStaticObjectField(Build.class, "BRAND", BRAND);
        XposedHelpers.setStaticObjectField(Build.class, "MODEL", MODEL);
        XposedHelpers.setStaticObjectField(Build.class, "DEVICE", DEVICE);
        XposedHelpers.setStaticObjectField(Build.class, "PRODUCT", PRODUCT);
        XposedHelpers.setStaticObjectField(Build.class, "HARDWARE", HARDWARE);
        XposedHelpers.setStaticObjectField(Build.class, "BOARD", BOARD);
        XposedHelpers.setStaticObjectField(Build.class, "ID", "OP611FL1");
        XposedHelpers.setStaticObjectField(Build.class, "FINGERPRINT", 
            "OnePlus/OP611FL1/OP611FL1:15/AP3A.240905.015.A2/OP611FL1:user/release-keys");

        // Hook SystemProperties.get() for broader coverage
        try {
            Class<?> systemProperties = XposedHelpers.findClass("android.os.SystemProperties", lpparam.classLoader);
            XposedBridge.hookAllMethods(systemProperties, "get", new XC_MethodHook() {
                @Override
                protected void beforeHookedMethod(MethodHookParam param) throws Throwable {
                    if (param.args.length == 0 || !(param.args[0] instanceof String)) return;
                    String key = (String) param.args[0];
                    if (key == null) return;

                    switch (key) {
                        case "ro.product.manufacturer":
                        case "ro.product.system.manufacturer":
                        case "ro.product.product.manufacturer":
                        case "ro.system.manufacturer":
                        case "ro.product.manufacturer_for_attestation":
                            param.setResult(MANUFACTURER);
                            break;
                        case "ro.product.brand":
                        case "ro.product.system.brand":
                        case "ro.product.brand_for_attestation":
                            param.setResult(BRAND);
                            break;
                        case "ro.product.model":
                        case "ro.product.product.model":
                        case "ro.product.system.model":
                        case "ro.product.vendor.model":
                        case "ro.product.model_for_attestation":
                            param.setResult(MODEL);
                            break;
                        case "ro.product.device":
                        case "ro.product.system.device":
                        case "ro.product.product.device":
                        case "ro.product.device_for_attestation":
                            param.setResult(DEVICE);
                            break;
                        case "ro.product.name":
                        case "ro.product.system.name":
                        case "ro.product.product.name":
                        case "ro.product.name_for_attestation":
                            param.setResult(NAME);
                            break;
                        case "ro.product.board":
                        case "ro.board.platform":
                            param.setResult(BOARD);
                            break;
                    }
                }
            });
        } catch (Throwable t) {
            XposedBridge.log("oplus15spoofer: Failed to hook SystemProperties: " + t);
        }
    }
}
