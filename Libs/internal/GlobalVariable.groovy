package internal

import com.kms.katalon.core.configuration.RunConfiguration
import com.kms.katalon.core.main.TestCaseMain


/**
 * This class is generated automatically by Katalon Studio and should not be modified or deleted.
 */
public class GlobalVariable {
     
    /**
     * <p></p>
     */
    public static Object G_Timeout
     
    /**
     * <p></p>
     */
    public static Object G_SiteURL
     
    /**
     * <p></p>
     */
    public static Object G_AppPath
     
    /**
     * <p></p>
     */
    public static Object G_platform
     
    /**
     * <p></p>
     */
    public static Object G_Language
     
    /**
     * <p></p>
     */
    public static Object G_AppName
     
    /**
     * <p></p>
     */
    public static Object G_UILabels
     

    static {
        try {
            def selectedVariables = TestCaseMain.getGlobalVariables('default')
			selectedVariables += TestCaseMain.getGlobalVariables(RunConfiguration.getExecutionProfile())
    
            G_Timeout = selectedVariables['G_Timeout']
            G_SiteURL = selectedVariables['G_SiteURL']
            G_AppPath = selectedVariables['G_AppPath']
            G_platform = selectedVariables['G_platform']
            G_Language = selectedVariables['G_Language']
            G_AppName = selectedVariables['G_AppName']
            G_UILabels = selectedVariables['G_UILabels']
            
        } catch (Exception e) {
            TestCaseMain.logGlobalVariableError(e)
        }
    }
}
