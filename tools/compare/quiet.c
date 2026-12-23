// Loaded into the copies that compare.py measures, and into nothing else. It keeps a measured app from getting in the way
// of the person at the Mac, and gives all apps the same conditions:
//   - it never becomes active, has no place in the Dock, and its windows open behind all others
//   - its windows get the size that COMPARE_FRAME says, once they are there
//   - where it would open the panel of macOS to choose a folder, it gets the one that COMPARE_FOLDER says
//   - its windows, but not the tabs behind another, count as visible however much covers them, so that no app is measured while it thinks that nobody looks
// Only the first process has it: the variable that loads it is taken away, so helpers and daemons are as they are shipped.
#include <dispatch/dispatch.h>
#include <mach-o/dyld.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <stdio.h>
#include <stdlib.h>

static int done;

static void nothing(id self, SEL _cmd, ...) {}
static signed char no(id self, SEL _cmd, ...) { return 0; }
/// What macOS answers: bit 1 is "visible", and bit 13 is always there. Electron compares the whole number.
enum { HIDDEN = 1 << 13, SEEN = HIDDEN | 1 << 1 };
static unsigned long seen(id self, SEL _cmd) { return SEEN; }
/// A tab of macOS is a window, and only the one that is chosen can be seen.
static unsigned long seen_tab(id self, SEL _cmd) {
    id tabs = ((id (*)(id, SEL))objc_msgSend)(self, sel_registerName("tabGroup"));
    if (tabs && ((id (*)(id, SEL))objc_msgSend)(tabs, sel_registerName("selectedWindow")) != self) return HIDDEN;
    return ((signed char (*)(id, SEL))objc_msgSend)(self, sel_registerName("isVisible")) ? SEEN : HIDDEN;
}

struct rect { double x, y, w, h; };
static void size(void *window) {
    struct rect it;
    const char *frame = getenv("COMPARE_FRAME");
    unsigned long style = ((unsigned long (*)(id, SEL))objc_msgSend)(window, sel_registerName("styleMask"));
    // Titled and resizable: neither a splash nor a menu.
    if ((style & 9) != 9 || !frame || sscanf(frame, "%lf,%lf,%lf,%lf", &it.x, &it.y, &it.w, &it.h) != 4)
        return ((void (*)(id, SEL))objc_msgSend)(window, sel_registerName("release"));
    ((void (*)(id, SEL, struct rect, signed char))objc_msgSend)(window, sel_registerName("setFrame:display:"), it, 1);
    ((void (*)(id, SEL))objc_msgSend)(window, sel_registerName("release"));
}
static void back(id self, SEL _cmd, ...) {
    ((void (*)(id, SEL, id))objc_msgSend)(self, sel_registerName("orderBack:"), 0);
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, 700000000), dispatch_get_main_queue(), ((id (*)(id, SEL))objc_msgSend)(self, sel_registerName("retain")), size);
}
static id folders(id self, SEL _cmd) {
    id text = ((id (*)(Class, SEL, const char *))objc_msgSend)(objc_getClass("NSString"), sel_registerName("stringWithUTF8String:"), getenv("COMPARE_FOLDER"));
    id url = ((id (*)(Class, SEL, id, signed char))objc_msgSend)(objc_getClass("NSURL"), sel_registerName("fileURLWithPath:isDirectory:"), text, 1);
    return ((id (*)(Class, SEL, id))objc_msgSend)(objc_getClass("NSArray"), sel_registerName("arrayWithObject:"), url);
}
static void chosen(id self, SEL _cmd, void (^then)(long)) { then(1); }
static void chosen_for(id self, SEL _cmd, id window, void (^then)(long)) { then(1); }
static long chosen_now(id self, SEL _cmd) { return 1; }
static signed char (*set_policy)(id, SEL, long);
static signed char policy(id self, SEL _cmd, long it) { return set_policy(self, _cmd, 1); }

/// Without asking the class anything: that would set AppKit up before its own libraries are.
static IMP put(Class in, const char *name, IMP with) {
    unsigned count = 0;
    Method *all = class_copyMethodList(in, &count);
    IMP was = NULL;
    for (unsigned at = 0; at < count; at++)
        if (sel_isEqual(method_getName(all[at]), sel_registerName(name))) was = method_setImplementation(all[at], with);
    free(all);
    return was;
}

/// For every library that is loaded, as an app may load AppKit late.
static void look(const struct mach_header *header, intptr_t slide) {
    Class app = objc_getClass("NSApplication"), window = objc_getClass("NSWindow"), running = objc_getClass("NSRunningApplication");
    if (done || !app || !window || !running) return;
    done = 1;
    set_policy = (void *)put(app, "setActivationPolicy:", (IMP)policy);
    put(app, "activateIgnoringOtherApps:", (IMP)nothing);
    put(app, "activate", (IMP)nothing);
    put(app, "requestUserAttention:", (IMP)no);
    put(objc_getClass("NSOpenPanel"), "URLs", (IMP)folders);
    for (int at = 0; at < 2; at++) {
        Class panel = objc_getClass(at ? "NSOpenPanel" : "NSSavePanel");
        put(panel, "beginWithCompletionHandler:", (IMP)chosen);
        put(panel, "beginSheetModalForWindow:completionHandler:", (IMP)chosen_for);
        put(panel, "runModal", (IMP)chosen_now);
    }
    put(running, "activateWithOptions:", (IMP)no);
    put(running, "activateFromApplication:options:", (IMP)no);
    put(window, "makeKeyAndOrderFront:", (IMP)back);
    put(window, "orderFront:", (IMP)back);
    put(window, "orderFrontRegardless", (IMP)back);
    put(window, "occlusionState", (IMP)seen_tab);
    put(app, "occlusionState", (IMP)seen);
}

__attribute__((constructor)) static void begin(void) {
    unsetenv("DYLD_INSERT_LIBRARIES");
    _dyld_register_func_for_add_image(look);
}
